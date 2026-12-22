"""Research note 21: tables from the shards ``split_dev.py`` and ``split_joined.mjs`` wrote.

python scripts/research/split_read.py <work> <count> <out folder>

Per system and split: true turns found and invented (mid-times within the tolerance), quiet
periods given a turn, median errors, and range error as a multiple of a solve told the true
turn times on the clean, complete bearings of the same periods (so messy or lost bearings
raise the multiple too). Intervals are a bootstrap over periods.
"""

from __future__ import annotations

import json
import pickle
import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import split_fast
from split_dev import PRIORS, net_spans, periods

SPLITS = {
    "man2": "Annex B, clean", "man2L": "Annex B, bearings lost in and after own turns",
    "man2A": "Annex B, all four errors", "shift": "busier targets, clean",
    "quiet": "steady targets, clean", "quietL": "steady targets, bearings lost",
    "quietA": "steady targets, all four errors",
}  # fmt: skip
CLASSICAL = ("control", "starts3", "swap")
BINS = (0.0, 11.0, 25.0, 50.0, 100.0)


def pairs(a: Any, b: Any, tol: float = 120.0) -> list[tuple[int, int]]:
    """Stated and true turns whose mid-times agree, one to one, nearest first come."""
    a, b = (np.asarray(x, float).reshape(-1, 2).mean(axis=1) for x in (a, b))
    free, out = list(range(len(b))), []
    for i, x in enumerate(a):
        j = min(free, key=lambda q: abs(b[q] - x), default=None)
        if j is not None and abs(b[j] - x) <= tol:
            free.remove(j)
            out.append((i, j))
    return out


def match(a: Any, b: Any, tol: float = 120.0) -> tuple[int, int]:
    n = len(pairs(a, b, tol))
    return len(a) - n, len(b) - n


def chord(theta: np.ndarray, knots: list[float], t: np.ndarray) -> np.ndarray:
    """Joined legs' track. A runaway fit is clipped at 1e7 m."""
    q = np.clip(np.asarray(theta, float), -1e7, 1e7)
    x, y = q[0] + q[2] * t, q[1] + q[3] * t
    vx, vy = np.full(t.shape, q[2]), np.full(t.shape, q[3])
    for j, k in enumerate(knots):
        h, on = np.maximum(t - k, 0), t > k
        x, y = x + q[4 + 2 * j] * h, y + q[5 + 2 * j] * h
        vx, vy = vx + q[4 + 2 * j] * on, vy + q[5 + 2 * j] * on
    return np.stack([x, y, vx, vy], axis=1)


def errors(st: np.ndarray, p: Any) -> list[float]:
    """Median |log range ratio|, course error (degrees) and speed error (m/s) over a period."""
    r, rt = (np.hypot(s[:, 0] - p.own[:, 0], s[:, 1] - p.own[:, 1]) for s in (st, p.tgt))
    c, ct = (np.arctan2(s[:, 2], s[:, 3]) for s in (st, p.tgt))
    v, vt = (np.hypot(s[:, 2], s[:, 3]) for s in (st, p.tgt))
    return [
        float(np.median(np.abs(np.log(np.maximum(r, 1) / rt)))),
        float(np.degrees(np.median(np.abs(np.angle(np.exp(1j * (c - ct))))))),
        float(np.median(np.abs(v - vt))),
    ]


def declare(path: list[dict[str, Any]], margin: float) -> dict[str, Any]:
    i = 0
    while i + 1 < len(path) and path[i]["evq"] - path[i + 1]["evq"] < margin:
        i += 1
    return path[i]


def vetoed(path: list[dict[str, Any]], prob: np.ndarray, least: float) -> dict[str, Any]:
    """The declared history, or the fullest one below it whose every turn the network also gives
    at least ``least`` within 90 s."""
    t = np.arange(len(prob)) * 30.0 + 15.0
    i = next(k for k, h in enumerate(path) if h is declare(path, 1.0))
    while i + 1 < len(path) and any(
        prob[(t >= a - 90) & (t <= b + 90)].max(initial=0) < least for a, b in path[i]["spans"]
    ):
        i += 1
    return path[i]


def pick(hs: list[dict[str, Any]]) -> dict[str, Any]:
    return max((h for h in hs if np.isfinite(h["evq"])), key=lambda h: h["evq"])


def token_loglik(prob: np.ndarray, spans: np.ndarray) -> float:
    a = np.arange(len(prob)) * 30.0
    y = np.zeros(len(prob), bool)
    for s, e in spans:
        y |= np.minimum(a + 25, e) - np.maximum(a - 5, s) > 5
    p = np.clip(prob, 1e-4, 1 - 1e-4)
    return float(np.where(y, np.log(p), np.log(1 - p)).sum())


def load(work: Path, what: str, split: str) -> dict[int, dict[str, Any]]:
    out = {}
    for f in work.glob(f"{what}-{split}-*.pkl"):
        out.update({d["ordinal"]: d for d in pickle.loads(f.read_bytes())})
    return out


def _reference(job: tuple[str, str, int, int]) -> dict[int, np.ndarray]:
    from tma2.timelate.run import history_reference

    split_fast.patch()
    work, split, count, k = job
    return {
        p.ordinal: history_reference(p.pb, p.spans, p.kinds, PRIORS["v3"])[0]
        for p in periods(work, split, count)
        if p.ordinal % 4 == k
    }


def references(work: Path, split: str, count: int) -> dict[int, np.ndarray]:
    f = work / f"reference-{split}.pkl"
    if not f.exists():
        with ProcessPoolExecutor(4) as ex:
            parts = ex.map(_reference, [(str(work), split, count, k) for k in range(4)])
        f.write_bytes(pickle.dumps({o: s for d in parts for o, s in d.items()}))
    out: dict[int, np.ndarray] = pickle.loads(f.read_bytes())
    return out


def boot(x: np.ndarray, how: Callable[..., np.ndarray] = np.mean) -> list[float]:
    ix = np.random.default_rng(0).integers(0, len(x), (4000, len(x)))
    return [float(q) for q in np.quantile(how(x[ix], axis=1), [0.025, 0.975])]


def net_histories(n: dict[str, Any]) -> list[dict[str, Any]]:
    """The arc fits at the network's turns (with gaps filled where bearings were lost)."""
    tag = "filled" if "prob_filled" in n else ""
    return [n[f"fit{q}{tag}"] for q in (0.2, 0.3, 0.5)]


def systems(
    o: int, p: Any, J: dict, N: dict, C: dict[str, dict]
) -> dict[str, tuple[Any, np.ndarray]]:
    j, n = J[o], N[o]
    out = {"joined legs (display)": (j["spans"], chord(np.array(j["theta"]), j["knots"], p.t))}
    for tag, d in C.items():
        for m in (1.0, 3.0):
            h = declare(d[o]["path"], m)
            out[f"{tag}, margin {m:.0f}"] = (h["spans"], h["states"])
    c = C["control"][o]
    h = vetoed(c["path"], n["prob"], 0.1)
    out["control, network veto 0.1"] = (h["spans"], h["states"])
    for q in (0.2, 0.3, 0.5):
        out[f"network {q}, own track"] = (net_spans(n["prob"], q, len(p.t)), n["direct"])
    for q in (0.2, 0.3, 0.5):
        out[f"network {q} + arc fit"] = (n[f"fit{q}"]["spans"], n[f"fit{q}"]["states"])
    if "prob_filled" in n:
        for q in (0.2, 0.3, 0.5):
            sp = net_spans(n["prob_filled"], q, len(p.t))
            out[f"network {q}, gaps filled, own track"] = (sp, n["direct_filled"])
        for q in (0.2, 0.3, 0.5):
            h = n[f"fit{q}filled"]
            out[f"network {q}, gaps filled + arc fit"] = (h["spans"], h["states"])
        h = vetoed(c["path"], n["prob_filled"], 0.1)
        out["control, network veto 0.1, gaps filled"] = (h["spans"], h["states"])
    pool = c["cands"] + c["path"]
    nets = net_histories(n)
    out["control, best evidence"] = (pick(pool)["spans"], pick(pool)["states"])
    h = pick(pool + nets)
    out["control + network starts, best evidence"] = (h["spans"], h["states"])
    fin = [x for x in pool + nets if np.isfinite(x["evq"])]
    prob = n.get("prob_filled", n["prob"])
    h = max(fin, key=lambda x: x["evq"] + 0.1 * token_loglik(prob, x["spans"]))
    out["same, plus 0.1 x network log-likelihood"] = (h["spans"], h["states"])
    return out


def turning(spans: Any, p: Any, widen: float = 0.0) -> tuple[int, int, int, int]:
    """Rows: true turning outside the stated turns, true turning, steady inside them, steady."""
    said, true = np.zeros(len(p.t), bool), np.zeros(len(p.t), bool)
    for a, b in spans:
        said |= (p.t >= a - widen) & (p.t <= b + widen)
    for a, b in p.spans:
        true |= (p.t > a) & (p.t < b)
    return int((true & ~said).sum()), int(true.sum()), int((said & ~true).sum()), int((~true).sum())


def paired(split: str, A: dict, others: dict[str, Callable[[int], list]], ps: dict) -> list[str]:
    """What more starts, moves or network histories add to the control's own pool."""
    out = []
    for name, extra in others.items():
        r = []
        for o, p in ps.items():
            base = A[o]["cands"] + A[o]["path"]
            a, b = pick(base), pick(base + extra(o))
            (ia, ma), (ib, mb) = match(a["spans"], p.spans), match(b["spans"], p.spans)
            e = [max(errors(h["states"], p)[0], 1e-3) for h in (a, b)]
            r.append([np.log(e[0] / e[1]), b["evq"] - a["evq"], ma - mb, ib - ia])
        x = np.array(r)
        g, up = np.exp(boot(x[:, 0])), x[:, 1] > 1
        there = np.exp(x[up, 0].mean()) if up.any() else float("nan")
        out.append(
            f"| {split} | {name} | {np.exp(x[:, 0].mean()):.2f} [{g[0]:.2f}, {g[1]:.2f}] |"
            f" {np.exp(np.median(x[:, 0])):.2f} | {up.sum()} of {len(x)} | {there:.2f} |"
            f" {x[:, 2].sum():+.0f} | {x[:, 3].sum():+.0f} |"
        )
    return out


def main() -> None:
    work, count, dest = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    split_fast.patch()
    main_rows, pair_rows, turn_rows, det_rows, time_rows = [], [], [], [], []
    summary: dict[str, Any] = {}
    for split, title in SPLITS.items():
        J = {d["ordinal"]: d for d in json.loads((work / f"joined-{split}.json").read_text())}
        N = load(work, "net", split)
        ps = {p.ordinal: p for p in periods(str(work), split, count)}
        C = {t: d for t in CLASSICAL if set(d := load(work, t, split)) >= set(ps)}
        if "control" not in C:
            continue
        ref = references(work, split.rstrip("LA"), count)
        T = sum(len(p.spans) for p in ps.values())
        rows: dict[str, list] = {}
        turn: dict[str, np.ndarray] = {}
        mids: dict[str, list[float]] = {}
        hits: dict[str, dict[float, list[int]]] = {}
        det = load(work, "detect", split)
        for o, p in ps.items():
            rr = max(errors(ref[o], p)[0], 1e-3)
            res = systems(o, p, J, N, C) | {"told the true turns": (p.spans, ref[o])}
            for name, (sp, st) in res.items():
                e = errors(st, p)
                inv, miss = match(sp, p.spans)
                near = [len(p.spans) - match(sp, p.spans, t)[1] for t in (60.0, 240.0)]
                rows.setdefault(name, []).append(
                    [len(p.spans) - miss, inv, len(sp) > 0, *e,
                     np.log(min(max(e[0], 1e-3), 5) / min(rr, 5)), *near]
                )  # fmt: skip
                pr = pairs(sp, p.spans)
                s = np.asarray(sp, float).reshape(-1, 2)
                mids.setdefault(name, []).extend(
                    float(abs(s[i].mean() - p.spans[j].mean())) for i, j in pr
                )
                turn[name] = turn.get(name, 0) + np.array(turning(sp, p))
                if name.startswith("joined"):
                    for w in (60, 120, 180):
                        k = f"{name}, widened {w} s each side"
                        turn[k] = turn.get(k, 0) + np.array(turning(sp, p, w))
                if o in det:
                    got = {j for _, j in pr}
                    for j, d in enumerate(det[o]["detectability"]):
                        b = max(x for x in BINS if d >= x)
                        h = hits.setdefault(name, {x: [0, 0] for x in BINS})[b]
                        h[0] += j in got
                        h[1] += 1
        main_rows += [f"\n### {title}: {len(ps)} periods, {T} true turns\n",
                      "| system | found | invented | F1 | periods given a turn | range % | course ° |"
                      " speed m/s | range ÷ told truth | over 2x | found within 60 / 240 s |",
                      "|" + "---|" * 11]  # fmt: skip
        for name, r in rows.items():
            x = np.array(r, float)
            f, i, q = x[:, 0].sum(), x[:, 1].sum(), x[:, 2].mean()
            g = np.exp(boot(x[:, 6]))
            m = np.median(x, axis=0)
            f1 = f"{2 * f / (f + i + T):.2f}" if T else "–"
            main_rows.append(
                f"| {name} | {f:.0f} | {i:.0f} | {f1} | {q:.2f} | {100 * m[3]:.1f} | {m[4]:.1f} |"
                f" {m[5]:.2f} | {np.exp(x[:, 6].mean()):.2f} [{g[0]:.2f}, {g[1]:.2f}] |"
                f" {np.mean(x[:, 6] > np.log(2)):.2f} | {x[:, 7].sum():.0f} / {x[:, 8].sum():.0f} |"
            )
            summary.setdefault(split, {})[name] = {
                "true": T, "found": f, "invented": i, "periods_given_a_turn": q,
                "range": m[3], "course_deg": m[4], "speed_mps": m[5],
                "range_over_truth": float(np.exp(x[:, 6].mean())), "interval": list(g),
            }  # fmt: skip
        extra: dict[str, Callable[[int], list]] = {
            "network histories": lambda o, N=N: net_histories(N[o])
        }
        for t, w in (("starts3", "three starts"), ("swap", "two-step moves")):
            if t in C:
                extra[w] = lambda o, d=C[t]: d[o]["cands"] + d[o]["path"]
        pair_rows += paired(split, C["control"], extra, ps)
        if T:
            for name, v in turn.items():
                mid = mids.get(name)
                md = f"{np.median(mid):.0f} / {np.quantile(mid, 0.9):.0f}" if mid else "–"
                turn_rows.append(
                    f"| {split} | {name} | {md} | {v[0] / v[1]:.2f} | {v[2] / v[3]:.2f} |"
                )
        for name, h in hits.items():
            det_rows.append(
                f"| {split} | {name} | " + " | ".join(f"{a} of {b}" for a, b in h.values()) + " |"
            )
        for name, d in ({"joined legs": J, "network + 3 arc fits": N} | C).items():
            s = [x["took"] for x in d.values()]
            time_rows.append(f"| {split} | {name} | {np.median(s):.2f} | {max(s):.1f} |")
    md = ["# Leg splitters on the same periods (generated by `scripts/research/split_read.py`)",
          "\nDevelopment readings on spent seed 341. Not registered.", *main_rows,
          "\n## What a wider search adds (best evidence, paired by period)\n",
          "| split | added | range error before ÷ after | median | evidence up by > 1 nat in |"
          " ratio there | turns found | turns invented |", "|" + "---|" * 8, *pair_rows,
          "\n## When the turns are placed\n",
          "| split | system | mid-time error, median / 90% (s) | turning time left in 'steady' legs |"
          " steady time given up |", "|" + "---|" * 5, *turn_rows,
          "\n## True turns found, by how detectable each is (the χ² its omission adds)\n",
          "| split | system | under 11 | 11–25 | 25–50 | 50–100 | over 100 |", "|" + "---|" * 7,
          *det_rows,
          "\n## Seconds a period (four processes on four cores)\n",
          "| split | system | median | longest |", "|---|---|---|---|", *time_rows]  # fmt: skip
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "tables.md").write_text("\n".join(md) + "\n")
    (dest / "summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
