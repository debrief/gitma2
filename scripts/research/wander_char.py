"""Spec 052, US1: what real course wander looks like (development tracks only, no seed).

Reads every development period of spec 049's real tracks, derives its manoeuvres with spec
049's registered rule, and measures course (and speed) between them:

- course range over 30, 60 and 120 minutes on periods with no derived manoeuvre;
- the course variogram D(τ) = E[(c(t + τ) − c(t))²] on quiet stretches (between derived
  manoeuvres, 60 s clear of each, at least 20 minutes long), sampled at 30 s;
- four candidate processes fitted to the variogram on half the vessels (by a hash of the
  period key) and compared by a Gaussian pseudo-likelihood of non-overlapping increments on the
  other half: a random walk in course (RW), a constant course rate per stretch (CL, curved
  legs), the two together (CL+RW), and an integrated Ornstein–Uhlenbeck course rate (IOU); each
  with a nugget for the smoother's own course noise;
- the chosen process simulated on straight 2-hour tracks at the real periods' speeds, passed
  through the same derived-manoeuvre rule, and its course range on the ones left quiet compared
  with the real quiet periods (SC-001: median and 90th percentile at 120 min within 20%).

    PYTHONPATH=src python scripts/research/wander_char.py --out experiments/20261205-wander-dev
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import minimize

from tma2.real import segment, split

STEP_S = 30.0
LAGS_MIN = (0.5, 1, 2, 5, 10, 20, 30, 45, 60, 90)
MARGIN_S = 60.0
MIN_STRETCH_S = 1200.0
KNOT = 0.514444


def _half(key: str) -> int:
    return hashlib.sha256(key.encode()).digest()[0] & 1


def load(cache: Path) -> list[dict[str, Any]]:
    if cache.exists():
        z = np.load(cache, allow_pickle=True)
        return list(z["recs"])
    recs = []
    for ordinal, tp in split.track_periods("development", 0, 10**6):
        der = segment.derive(tp.tgt)
        recs.append(
            {
                "ordinal": ordinal,
                "key": tp.key.split(":")[0] if ":" in tp.key else tp.key,
                "vclass": tp.vclass,
                "tgt": tp.tgt[::6].astype(np.float64),  # 30 s rows
                "spans": [(m["start_index"] // 6, m["end_index"] // 6) for m in der],
            }
        )
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, recs=np.array(recs, dtype=object))
    return recs


def stretches(rec: dict[str, Any]) -> list[np.ndarray]:
    """Quiet stretches of a period: [K, 2] (t, unwrapped course) between derived manoeuvres."""
    tgt = rec["tgt"]
    n = len(tgt)
    ok = np.ones(n, bool)
    pad = int(MARGIN_S / STEP_S)
    for a, b in rec["spans"]:
        ok[max(0, a - pad) : min(n, b + pad + 1)] = False
    out = []
    i = 0
    while i < n:
        if not ok[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and ok[j + 1]:
            j += 1
        if (j - i) * STEP_S >= MIN_STRETCH_S:
            c = np.unwrap(tgt[i : j + 1, 3])
            out.append(np.stack([tgt[i : j + 1, 0], c, tgt[i : j + 1, 4]], axis=1))
        i = j + 1
    return out


def increments(sts: list[np.ndarray], lag_min: float, overlap: bool) -> np.ndarray:
    k = int(round(lag_min * 60 / STEP_S))
    out = []
    for s in sts:
        c = s[:, 1]
        if len(c) <= k:
            continue
        idx = np.arange(0, len(c) - k, 1 if overlap else k)
        out.append(c[idx + k] - c[idx])
    return np.concatenate(out) if out else np.zeros(0)


FIT_LAGS = (
    10,
    20,
    30,
    45,
    60,
    90,
)  # slow wander: shorter lags carry the smoother's own course noise
_F = np.concatenate([np.linspace(0, 1e-4, 400, endpoint=False), np.geomspace(1e-4, 0.1, 3000)])
_DF = np.diff(np.concatenate([_F, [0.1]]))


def d_model(name: str, p: np.ndarray, tau: np.ndarray) -> np.ndarray:
    """Base variogram (rad²) at lag τ (s), without the nugget; p in log space; the last two
    parameters are the nugget sd and (mixtures only) the sd of the log intensity."""
    e = np.exp(p)
    if name == "RW":
        return e[0] ** 2 * tau
    if name == "CL":
        return e[0] ** 2 * tau**2
    if name == "OU":
        # Course pulled back to its set course (time constant T): a random walk at short lags,
        # bounded at long ones.
        s2, T = e[0] ** 2, e[1]
        return 2 * s2 * (1 - np.exp(-tau / T))
    raise ValueError(name)


N_BASE = {"RW": 1, "CL": 1, "OU": 2}
START_BASE = {"RW": [1e-4], "CL": [1e-5], "OU": [0.1, 3600.0]}
_GH_X, _GH_W = np.polynomial.hermite_e.hermegauss(24)
_GH_W = _GH_W / _GH_W.sum()


def stats(sts: list[np.ndarray]) -> np.ndarray:
    """[stretches, lags, 2]: count and sum of squares of non-overlapping increments."""
    out = np.zeros((len(sts), len(FIT_LAGS), 2))
    for i, s in enumerate(sts):
        for j, lag in enumerate(FIT_LAGS):
            inc = increments([s], lag, False)
            out[i, j] = inc.size, float(np.sum(inc**2))
    return out


def nll(name: str, p: np.ndarray, st: np.ndarray, mix: bool) -> float:
    nb = N_BASE[name]
    d = d_model(name, p[:nb], np.array(FIT_LAGS, float) * 60.0)  # [L]
    nug2 = 2 * math.exp(p[nb]) ** 2
    ks = np.exp(math.exp(p[nb + 1]) * _GH_X) if mix else np.ones(1)
    w = _GH_W if mix else np.ones(1)
    v = ks[:, None] ** 2 * d[None, :] + nug2  # [K, L]
    n, ss = st[:, :, 0], st[:, :, 1]  # [S, L]
    ll = -0.5 * (ss[:, None, :] / v[None]) - 0.5 * n[:, None, :] * np.log(2 * math.pi * v[None])
    ll = ll.sum(axis=2)  # [S, K]
    m = ll.max(axis=1, keepdims=True)
    return float(-np.sum(m[:, 0] + np.log(np.exp(ll - m) @ w)))


def fit(name: str, st: np.ndarray, mix: bool) -> np.ndarray:
    p0 = np.log(START_BASE[name] + [0.01] + ([1.0] if mix else []))
    best = None
    for jitter in (0.0, 0.7, -0.7, 1.5):
        r = minimize(
            lambda p: nll(name, p, st, mix),
            p0 + jitter,
            method="Nelder-Mead",
            options={"maxiter": 8000, "xatol": 1e-5, "fatol": 1e-4},
        )
        if best is None or r.fun < best.fun:
            best = r
    assert best is not None
    return np.asarray(best.x)


def crange(c: np.ndarray) -> float:
    return float(np.degrees(c.max() - c.min()))


def stretch_window_ranges(sts: list[np.ndarray], minutes: int) -> np.ndarray:
    """Course range over non-overlapping windows inside quiet stretches."""
    k = int(minutes * 60 / STEP_S)
    out = []
    for x in sts:
        c = x[:, 1]
        for a in range(0, len(c) - k, k):
            out.append(crange(c[a : a + k + 1]))
    return np.array(out)


def window_ranges(recs: list[dict[str, Any]], minutes: int) -> np.ndarray:
    k = int(minutes * 60 / STEP_S)
    out = []
    for r in recs:
        c = np.unwrap(r["tgt"][:, 3])
        for a in range(0, len(c) - k + 1, k):
            out.append(crange(c[a : a + k + 1]))
    return np.array(out)


def course_path(
    name: str, p: np.ndarray, mix: bool, rng: np.random.Generator, steps: int, dt: float
) -> np.ndarray:
    """One draw of the course deviation (rad) at ``steps`` rows ``dt`` apart (no nugget)."""
    nb = N_BASE[name]
    e = np.exp(p[:nb])
    k = math.exp(math.exp(p[nb + 1]) * rng.normal()) if mix else 1.0
    t = np.arange(steps) * dt
    if name == "RW":
        return np.concatenate(
            [[0.0], np.cumsum(rng.normal(0, k * e[0] * math.sqrt(dt), steps - 1))]
        )
    if name == "CL":
        out: np.ndarray = rng.normal(0, k * e[0]) * t
        return out
    sd, T = k * e[0], e[1]
    a = math.exp(-dt / T)
    z = rng.normal(0, 1, steps)
    c = np.empty(steps)
    c[0] = sd * z[0]
    qn = sd * math.sqrt(1 - a * a)
    for i in range(1, steps):
        c[i] = a * c[i - 1] + qn * z[i]
    return c


def simulate(
    name: str, p: np.ndarray, mix: bool, speeds: np.ndarray, rng: np.random.Generator, n: int
) -> list[dict[str, Any]]:
    """Straight 2-hour tracks at real speeds with the fitted process on course (no nugget),
    at 5 s rows so the derived rule sees what it sees on real tracks."""
    dt, steps = 5.0, 1441
    t = np.arange(steps) * dt
    out = []
    for _ in range(n):
        c = course_path(name, p, mix, rng, steps, dt) + rng.uniform(0, 2 * math.pi)
        v = float(rng.choice(speeds))
        x = np.concatenate([[0.0], np.cumsum(v * np.sin(c[:-1]) * dt)])
        y = np.concatenate([[0.0], np.cumsum(v * np.cos(c[:-1]) * dt)])
        tgt = np.stack([t, x, y, np.mod(c, 2 * math.pi), np.full(steps, v)], axis=1)
        der = segment.derive(tgt)
        out.append(
            {
                "tgt": tgt[::6],
                "spans": [(m["start_index"] // 6, m["end_index"] // 6) for m in der],
            }
        )
    return out


def q(a: np.ndarray, p: float) -> float:
    return float(np.quantile(a, p)) if a.size else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--cache", default="/tmp/claude-0/wander-dev-cache.npz")
    ap.add_argument("--sims", type=int, default=2000)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs = load(Path(a.cache))
    quiet = [r for r in recs if not r["spans"]]
    s: dict[str, Any] = {
        "periods": len(recs),
        "quiet_periods": len(quiet),
        "vessels": len({r["key"] for r in recs}),
        "classes": {},
    }

    # Course and speed range on quiet periods.
    s["course_range_deg"] = {
        str(m): {"median": q(w, 0.5), "p90": q(w, 0.9), "n": int(w.size)}
        for m in (30, 60, 120)
        for w in [window_ranges(quiet, m)]
    }
    sp = np.array([float(np.ptp(r["tgt"][:, 4])) / KNOT for r in quiet])
    s["speed_range_kn_120"] = {"median": q(sp, 0.5), "p90": q(sp, 0.9)}
    for cl in sorted({r["vclass"] for r in recs}):
        rq = [r for r in quiet if r["vclass"] == cl]
        w = window_ranges(rq, 120)
        s["classes"][cl] = {
            "periods": sum(r["vclass"] == cl for r in recs),
            "quiet": len(rq),
            "course_range_120_median": q(w, 0.5),
            "course_range_120_p90": q(w, 0.9),
        }

    # Variogram, fits and held-out comparison.
    st = {h: [x for r in recs if _half(r["key"]) == h for x in stretches(r)] for h in (0, 1)}
    s["stretches"] = {str(h): len(v) for h, v in st.items()}
    s["stretch_hours"] = {
        str(h): float(sum((x[-1, 0] - x[0, 0]) for x in v) / 3600) for h, v in st.items()
    }
    all_st = st[0] + st[1]
    s["variogram_deg2"] = {
        str(lag): float(np.degrees(1) ** 2 * np.mean(increments(all_st, lag, True) ** 2))
        for lag in LAGS_MIN
    }
    data = {h: stats(st[h]) for h in (0, 1)}
    both = np.concatenate([data[0], data[1]])
    fits: dict[str, Any] = {}
    for name in N_BASE:
        for mix in (False, True):
            key = name + ("-mix" if mix else "")
            rows = {}
            for tr in (0, 1):
                p = fit(name, data[tr], mix)
                rows[str(tr)] = {
                    "params": p.tolist(),
                    "heldout_nll": nll(name, p, data[1 - tr], mix),
                }
            p_all = fit(name, both, mix)
            lags = np.array(LAGS_MIN, float) * 60.0
            d = d_model(name, p_all[: N_BASE[name]], lags)
            k2 = math.exp(2 * math.exp(p_all[N_BASE[name] + 1]) ** 2) if mix else 1.0
            nug2 = 2 * math.exp(p_all[N_BASE[name]]) ** 2
            fits[key] = {
                "name": name,
                "mix": mix,
                "folds": rows,
                "heldout_nll": rows["0"]["heldout_nll"] + rows["1"]["heldout_nll"],
                "params_all": p_all.tolist(),
                "readable": readable(name, p_all, mix),
                "variogram_deg2": {
                    str(lag): float(np.degrees(1) ** 2 * (k2 * d[i] + nug2))
                    for i, lag in enumerate(LAGS_MIN)
                },
            }
            print(key, round(fits[key]["heldout_nll"], 1), fits[key]["readable"], flush=True)
    s["fits"] = fits
    best = min(fits, key=lambda k: fits[k]["heldout_nll"])
    s["chosen"] = best

    # Per-stretch constant rates (what ctl-w's per-leg rate would see).
    rates = []
    for x in all_st:
        tt = x[:, 0] - x[0, 0]
        rates.append(np.polyfit(tt, x[:, 1], 1)[0])
    ra = np.degrees(np.array(rates)) * 60  # deg/min
    s["stretch_rate_deg_min"] = {
        "sd": float(np.std(ra)),
        "median_abs": q(np.abs(ra), 0.5),
        "p90_abs": q(np.abs(ra), 0.9),
        "n": int(ra.size),
    }

    rw = stretch_window_ranges(all_st, 60)
    s["stretch60"] = {"median": q(rw, 0.5), "p90": q(rw, 0.9), "n": int(rw.size)}

    # SC-001 check for every candidate, through the same derived rule.
    rng = np.random.default_rng(52)
    speeds = np.array([float(np.median(r["tgt"][:, 4])) for r in recs])
    real120 = s["course_range_deg"]["120"]
    sims: dict[str, Any] = {}
    for name in fits:
        f = fits[name]
        sm = simulate(f["name"], np.array(f["params_all"]), f["mix"], speeds, rng, a.sims)
        sq = [r for r in sm if not r["spans"]]
        sw = stretch_window_ranges([x for r in sm for x in stretches(r)], 60)
        w = window_ranges(sq, 120)
        med, p90 = q(w, 0.5), q(w, 0.9)
        sims[name] = {
            "quiet_share": len(sq) / len(sm),
            "stretch60_median": q(sw, 0.5),
            "stretch60_p90": q(sw, 0.9),
            "stretch60_median_ratio": q(sw, 0.5) / s["stretch60"]["median"],
            "stretch60_p90_ratio": q(sw, 0.9) / s["stretch60"]["p90"],
            "median": med,
            "p90": p90,
            "median_ratio": med / real120["median"],
            "p90_ratio": p90 / real120["p90"],
            "passes": bool(
                abs(med / real120["median"] - 1) <= 0.2 and abs(p90 / real120["p90"] - 1) <= 0.2
            ),
        }
    s["simulated_check"] = sims
    s["real_quiet_share"] = len(quiet) / len(recs)
    pcr_main(recs, s, a.sims)
    # Real against real: the same statistics on the two halves of the vessels. This is the
    # spread any wander source fitted on one half can be expected to show on the other.
    halves = {}
    for h in (0, 1):
        qp = [r for r in recs if not r["spans"] and _half(r["key"]) == h]
        stq = [np.stack([r["tgt"][:, 0], np.unwrap(r["tgt"][:, 3]), r["tgt"][:, 4]], 1) for r in qp]
        sth = [x for r in recs if _half(r["key"]) == h for x in stretches(r)]
        halves[str(h)] = {
            "quiet_periods": len(qp),
            "quiet_range120": [q(window_ranges(qp, 120), u) for u in QS],
            "quiet_range60": [q(stretch_window_ranges(stq, 60), u) for u in QS],
            "stretch_range60": [q(stretch_window_ranges(sth, 60), u) for u in QS],
        }
    s["halves"] = {"quantiles": list(QS), **halves}
    print("PCR", json.dumps(s["pcr"], indent=1))
    (out / "summary.json").write_text(json.dumps(s, indent=1) + "\n")
    print(json.dumps({k: s[k] for k in ("periods", "quiet_periods", "chosen")}, indent=1))
    for name, f in fits.items():
        print(name, round(f["heldout_nll"], 1), sims[name])


def readable(name: str, p: np.ndarray, mix: bool) -> dict[str, float]:
    nb = N_BASE[name]
    e = np.exp(p)
    r = {"nugget_deg": float(np.degrees(e[nb]))}
    if mix:
        r["log_intensity_sd"] = float(e[nb + 1])
    if name == "RW":
        r["rw_deg_per_sqrt_min"] = float(np.degrees(e[0]) * math.sqrt(60))
    elif name == "CL":
        r["rate_sd_deg_min"] = float(np.degrees(e[0]) * 60)
    else:
        r["course_sd_deg"] = float(np.degrees(e[0]))
        r["T_min"] = float(e[1] / 60)
    return r


# --- Piecewise-constant course rate (PCR): segments of random length (exponential, mean D),
# each with its own course rate, magnitude log-normal (median m, log sd η), sign random. Fitted
# by matching quantiles of the 2-minute rate and the 60-minute course range on quiet stretches
# (half 0), checked on half 1. Development choice, not a likelihood.

QS = (0.1, 0.25, 0.5, 0.75, 0.9, 0.95)


def rates2(sts: list[np.ndarray]) -> np.ndarray:
    return np.concatenate(
        [np.degrees(np.abs(x[4:, 1] - x[:-4, 1])) / 2.0 for x in sts if len(x) > 4]
    )


def pcr_course(
    d_min: float, m_deg_min: float, eta: float, rng: np.random.Generator, steps: int, dt: float
) -> np.ndarray:
    t_end = steps * dt
    rate = np.empty(steps)
    t, i = 0.0, 0
    while i < steps:
        seg = rng.exponential(d_min * 60.0)
        r = math.radians(m_deg_min / 60.0) * math.exp(eta * rng.normal()) * rng.choice((-1.0, 1.0))
        j = min(steps, int(math.ceil((t + seg) / dt)))
        rate[i:j] = r
        t += seg
        i = max(j, i + 1) if t < t_end else steps
    return np.concatenate([[0.0], np.cumsum(rate[:-1] * dt)])


def pcr_stretches(
    d_min: float, m: float, eta: float, lengths: np.ndarray, rng: np.random.Generator
) -> list[np.ndarray]:
    out = []
    for n in lengths:
        c = pcr_course(d_min, m, eta, rng, int(n), STEP_S)
        out.append(np.stack([np.arange(int(n)) * STEP_S, c, np.zeros(int(n))], axis=1))
    return out


def pcr_stats(sts: list[np.ndarray]) -> np.ndarray:
    return np.log(
        np.concatenate(
            [np.quantile(rates2(sts), QS), np.quantile(stretch_window_ranges(sts, 60), QS)]
        )
        + 1e-3
    )


def pcr_fit(sts: list[np.ndarray], rng: np.random.Generator) -> dict[str, Any]:
    target = pcr_stats(sts)
    lengths = np.array([len(x) for x in sts])
    best: dict[str, Any] | None = None
    for d in (2, 3, 5, 8, 12, 20, 30):
        for m in (0.03, 0.06, 0.1, 0.15, 0.25, 0.4, 0.6):
            for eta in (0.8, 1.2, 1.6, 2.0, 2.4):
                sim = pcr_stats(pcr_stretches(d, m, eta, lengths, rng))
                loss = float(np.sum((sim - target) ** 2))
                if best is None or loss < best["loss"]:
                    best = {"D_min": d, "median_rate_deg_min": m, "eta": eta, "loss": loss}
    assert best is not None
    return best


def pcr_main(recs: list[dict[str, Any]], s: dict[str, Any], n_sims: int) -> None:
    rng = np.random.default_rng(5252)
    st = {h: [x for r in recs if _half(r["key"]) == h for x in stretches(r)] for h in (0, 1)}
    f = pcr_fit(st[0], rng)
    lengths = np.array([len(x) for x in st[1]])
    sim1 = pcr_stretches(f["D_min"], f["median_rate_deg_min"], f["eta"], lengths, rng)
    real1, simq = np.exp(pcr_stats(st[1])), np.exp(pcr_stats(sim1))
    f["heldout"] = {
        "quantiles": list(QS),
        "real_rate2": real1[: len(QS)].tolist(),
        "sim_rate2": simq[: len(QS)].tolist(),
        "real_range60": real1[len(QS) :].tolist(),
        "sim_range60": simq[len(QS) :].tolist(),
        "loss": float(np.sum(np.log(simq / real1) ** 2)),
    }
    # Gaussian candidates' held-out loss on the same statistics, for comparison.
    others = {}
    for key, g in s["fits"].items():
        sims_g = []
        for n in lengths:
            c = course_path(g["name"], np.array(g["params_all"]), g["mix"], rng, int(n), STEP_S)
            sims_g.append(np.stack([np.arange(int(n)) * STEP_S, c, np.zeros(int(n))], axis=1))
        others[key] = float(np.sum((pcr_stats(sims_g) - np.log(real1 + 1e-3)) ** 2))
    f["heldout_loss_gaussian"] = others
    # SC-001 on quiet periods through the derived rule.
    speeds = np.array([float(np.median(r["tgt"][:, 4])) for r in recs])
    dt, steps = 5.0, 1441
    t = np.arange(steps) * dt
    sm = []
    for _ in range(n_sims):
        c = pcr_course(f["D_min"], f["median_rate_deg_min"], f["eta"], rng, steps, dt)
        c = c + rng.uniform(0, 2 * math.pi)
        v = float(rng.choice(speeds))
        x = np.concatenate([[0.0], np.cumsum(v * np.sin(c[:-1]) * dt)])
        y = np.concatenate([[0.0], np.cumsum(v * np.cos(c[:-1]) * dt)])
        tgt = np.stack([t, x, y, np.mod(c, 2 * math.pi), np.full(steps, v)], axis=1)
        der = segment.derive(tgt)
        sm.append(
            {
                "tgt": tgt[::6],
                "spans": [(mm["start_index"] // 6, mm["end_index"] // 6) for mm in der],
            }
        )
    sq = [r for r in sm if not r["spans"]]
    w = window_ranges(sq, 120)
    real120 = s["course_range_deg"]["120"]
    f["sc001"] = {
        "quiet_share": len(sq) / len(sm),
        "real_quiet_share": s["real_quiet_share"],
        "median": q(w, 0.5),
        "p90": q(w, 0.9),
        "median_ratio": q(w, 0.5) / real120["median"],
        "p90_ratio": q(w, 0.9) / real120["p90"],
        "passes": bool(
            abs(q(w, 0.5) / real120["median"] - 1) <= 0.2
            and abs(q(w, 0.9) / real120["p90"] - 1) <= 0.2
        ),
    }
    s["pcr"] = f


if __name__ == "__main__":
    main()
