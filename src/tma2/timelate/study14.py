"""Spec 046's readings of ``run14`` records: the stated interval for log range ratio, course
and speed (within-candidate Laplace sd and between-candidate spread, scaled), its coverage,
normalised squared error and width, by thirds of the bound, by agreeing or disputed candidates.
"""

from __future__ import annotations

from typing import Any

import numpy as np

Z90 = 1.6448536269514722
NAMES = ("range", "course", "speed")
nan = float("nan")


def wrap(d: np.ndarray) -> np.ndarray:
    """Course differences into [-π, π)."""
    out: np.ndarray = (d + np.pi) % (2 * np.pi) - np.pi
    return out


def errors(q: np.ndarray, truth: np.ndarray) -> np.ndarray:
    """[..., 3] signed errors: log range ratio, course (wrapped), speed."""
    e: np.ndarray = q - truth
    e[..., 1] = wrap(e[..., 1])
    return e


def raw_look(arr: dict[str, np.ndarray], recs: list[dict[str, Any]]) -> dict[str, Any]:
    """The declared history's own Laplace 90% interval (no scale, no spread): coverage and
    median normalised squared error per quantity, on rows where it is stated."""
    e = errors(arr["q_ctl"][:, 0].astype(np.float64), arr["q_true"].astype(np.float64))
    sd = arr["sd_ctl"][:, 0].astype(np.float64)
    cov: dict[str, Any] = {}
    for k, name in enumerate(NAMES):
        ok = np.isfinite(e[:, k]) & np.isfinite(sd[:, k]) & (sd[:, k] > 0)
        z = e[ok, k] / sd[ok, k]
        cov[name] = {
            "rows": int(ok.sum()),
            "coverage": float(np.mean(np.abs(z) <= Z90)) if ok.any() else nan,
            "median_nse": float(np.median(z * z)) if ok.any() else nan,
        }
    ncand = [len(r["ctl"].get("cands", [])) for r in recs]
    return {
        "periods": len(recs),
        "failed": sum(bool(r["ctl"].get("failed")) for r in recs),
        "candidates_median": float(np.median(ncand)) if ncand else float("nan"),
        "seconds_median": float(np.median([r["ctl"]["seconds"] for r in recs])),
        "raw_coverage": cov,
    }


UNDETERMINED = np.pi / 2  # a course half-width beyond this is stated as "undetermined"
TOL = 120.0  # s: the match tolerance for "same history" (spec 015's)


def cand_weights(evid: np.ndarray, temp: float) -> np.ndarray:
    """[K] candidate probabilities at temperature ``temp`` (NaN slots get 0)."""
    e = np.where(np.isfinite(evid), evid, -np.inf) / temp
    w = np.exp(e - np.max(e))
    out: np.ndarray = w / w.sum()
    return out


def spread(q: np.ndarray, w: np.ndarray) -> np.ndarray:
    """[n, 3] between-candidate sd about the declared history (slot 0): Σ w_j (q_j − q_0)²,
    course differences wrapped. ``q`` [n, 1 + K, 3], ``w`` [K]."""
    d = q[:, 1:, :] - q[:, :1, :]
    d[..., 1] = wrap(d[..., 1])
    d = np.where(np.isfinite(d), d, 0.0)
    out: np.ndarray = np.sqrt(np.einsum("k,nkc->nc", w, d * d))
    return out


def period_inputs(
    arr: dict[str, np.ndarray], recs: list[dict[str, Any]], temp: float
) -> dict[str, np.ndarray]:
    """Per row: signed error of the declared history, its Laplace sd, the candidates' spread
    at ``temp`` and the period's ordinal (rows of failed periods kept, NaN)."""
    period = arr["period"]
    err = errors(arr["q_ctl"][:, 0].astype(np.float64), arr["q_true"].astype(np.float64))
    sd0 = arr["sd_ctl"][:, 0].astype(np.float64)
    sb = np.full_like(sd0, np.nan)
    by = {int(r["ordinal"]): r for r in recs}
    for o in np.unique(period):
        rows = np.flatnonzero(period == o)
        c = by[int(o)]["ctl"]
        if c.get("failed"):
            continue
        ev = np.full(arr["q_ctl"].shape[1] - 1, np.nan)
        k = min(len(c["cands"]), ev.size)
        ev[:k] = [x["evidence"] for x in c["cands"][:k]]
        sb[rows] = spread(arr["q_ctl"][rows].astype(np.float64), cand_weights(ev, temp))
    return {"err": err, "sd0": sd0, "sb": sb, "period": period}


def stated(sd0: np.ndarray, sb: np.ndarray, a: float, b: float) -> np.ndarray:
    """The stated sd: within (scaled by a) and between (scaled by b) added in quadrature."""
    out: np.ndarray = np.sqrt((a * sd0) ** 2 + (b * sb) ** 2)
    return out


def interval_score(err: np.ndarray, half: np.ndarray, alpha: float = 0.10) -> np.ndarray:
    """Gneiting and Raftery's interval score of [−half, +half] about the estimate."""
    out: np.ndarray = 2 * half + (2 / alpha) * np.maximum(np.abs(err) - half, 0.0)
    return out


A_GRID = np.round(np.exp(np.linspace(np.log(0.5), np.log(8.0), 29)), 4)
B_GRID = np.round(np.concatenate([[0.0], np.exp(np.linspace(np.log(0.25), np.log(4.0), 17))]), 4)


def fit_scales(x: dict[str, np.ndarray]) -> dict[str, dict[str, float]]:
    """Per quantity, (a, b) on the grids minimising the mean interval score of the 90%
    interval on rows where it is stated (and, for course, determined); and the
    constant-width control's half-width (the 90th percentile of |error|)."""
    out: dict[str, dict[str, float]] = {}
    for k, name in enumerate(NAMES):
        e, s0, sb = x["err"][:, k], x["sd0"][:, k], x["sb"][:, k]
        ok = np.isfinite(e) & np.isfinite(s0) & np.isfinite(sb)
        best = (np.inf, 1.0, 0.0)
        for a in A_GRID:
            for b in B_GRID:
                h = Z90 * stated(s0[ok], sb[ok], float(a), float(b))
                if name == "course":
                    h = np.where(h > UNDETERMINED, np.pi, h)  # undetermined: the whole circle
                sc = float(np.mean(interval_score(e[ok], h)))
                if sc < best[0]:
                    best = (sc, float(a), float(b))
        # the interval score's (a, b) under-cover where errors are heavy-tailed: one factor
        # brings the pooled fit-seed coverage to 90%
        sw = stated(s0[ok], sb[ok], best[1], best[2])
        det = Z90 * sw <= UNDETERMINED if name == "course" else np.ones(sw.size, dtype=bool)
        fac = float(np.quantile(np.abs(e[ok][det] / sw[det]), 0.90) / Z90)
        out[name] = {
            "a": round(best[1] * fac, 4),
            "b": round(best[2] * fac, 4),
            "factor": round(fac, 4),
            "score": best[0],
            "constant": float(np.quantile(np.abs(e[ok]), 0.90)),
            "rows": int(ok.sum()),
        }
    return out


def read_rows(
    x: dict[str, np.ndarray], fit: dict[str, dict[str, float]], mask: np.ndarray
) -> dict[str, Any]:
    """Coverage, median normalised squared error, mean interval score (and the constant
    control's), mean half-width and, for course, the undetermined share, on rows ``mask``."""
    out: dict[str, Any] = {}
    for k, name in enumerate(NAMES):
        e, s0, sb = x["err"][:, k], x["sd0"][:, k], x["sb"][:, k]
        ok = mask & np.isfinite(e) & np.isfinite(s0) & np.isfinite(sb)
        sd = stated(s0[ok], sb[ok], fit[name]["a"], fit[name]["b"])
        h = Z90 * sd
        und = h > UNDETERMINED if name == "course" else np.zeros(h.size, dtype=bool)
        det = ~und
        z = e[ok][det] / sd[det]
        hs = np.where(und, np.pi, h)
        c = np.full(e[ok].size, fit[name]["constant"])
        out[name] = {
            "rows": int(ok.sum()),
            "undetermined": float(und.mean()) if ok.any() else nan,
            "coverage": float(np.mean(np.abs(z) <= Z90)) if det.any() else nan,
            "median_nse": float(np.median(z * z)) if det.any() else nan,
            "half_width_median": float(np.median(h[det])) if det.any() else nan,
            "score": float(np.mean(interval_score(e[ok], hs))) if ok.any() else nan,
            "score_constant": float(np.mean(interval_score(e[ok], c))) if ok.any() else nan,
        }
    return out


def coverage_ci(
    x: dict[str, np.ndarray],
    fit: dict[str, dict[str, float]],
    mask: np.ndarray,
    reps: int = 2000,
    seed: int = 0,
) -> dict[str, list[float]]:
    """Period-bootstrap 95% intervals of the coverage per quantity on rows ``mask``."""
    rng = np.random.default_rng(seed)
    per = x["period"]
    ords = np.unique(per[mask])
    hit: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for k, name in enumerate(NAMES):
        e, s0, sb = x["err"][:, k], x["sd0"][:, k], x["sb"][:, k]
        sd = stated(s0, sb, fit[name]["a"], fit[name]["b"])
        ok = mask & np.isfinite(e) & np.isfinite(sd)
        if name == "course":
            ok &= Z90 * sd <= UNDETERMINED
        cov = np.abs(e) <= Z90 * sd
        h = np.array([np.sum(cov[ok & (per == o)]) for o in ords], dtype=np.float64)
        n = np.array([np.sum(ok & (per == o)) for o in ords], dtype=np.float64)
        hit[name] = (h, n)
    out: dict[str, list[float]] = {}
    for name, (h, n) in hit.items():
        if n.sum() == 0:
            out[name] = [float("nan"), float("nan")]
            continue
        idx = rng.integers(0, ords.size, (reps, ords.size))
        bs = h[idx].sum(1) / np.maximum(n[idx].sum(1), 1)
        out[name] = [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]
    return out


T_GRID = np.round(np.exp(np.linspace(np.log(0.25), np.log(16.0), 25)), 4)


def _spans(h: dict[str, Any]) -> np.ndarray:
    return np.asarray(h["spans"], dtype=np.float64).reshape(-1, 2)


def history_rows(recs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per answered period: the evidences of the distinct histories (the declared one first,
    candidates that are the same history as it merged into it), and whether the declared
    history is right (``same_history`` with the truth, cut-aware, at ``TOL``)."""
    from .match import same_history

    out = []
    for r in recs:
        c = r["ctl"]
        if c.get("failed"):
            continue
        dec = _spans(c)
        right = same_history(_spans({"spans": r["true"]}), dec, TOL, r.get("true_cut"))
        decl_ev = c["path"][c["declared"]]["evidence"]
        same: list[float] = [decl_ev]
        other: list[float] = []
        for x in c["cands"]:
            (same if same_history(dec, _spans(x), TOL) else other).append(x["evidence"])
        out.append(
            {
                "ordinal": r["ordinal"],
                "right": bool(right),
                "same": same,
                "other": other,
                "manoeuvres": len(r["true"]),
            }
        )
    return out


def p_declared(h: dict[str, Any], temp: float) -> float:
    """The declared history's probability at ``temp``: its own evidence or the best of the
    candidates that match it, against every other candidate."""
    top = max(h["same"])
    ev = np.array([top, *h["other"]]) / temp
    w = np.exp(ev - ev.max())
    return float(w[0] / w.sum())


def fit_temperature(hs: list[dict[str, Any]]) -> dict[str, float]:
    """The temperature on ``T_GRID`` maximising the Bernoulli likelihood of "declared right"."""
    y = np.array([h["right"] for h in hs], dtype=np.float64)
    best = (-np.inf, 1.0)
    for t in T_GRID:
        p = np.clip([p_declared(h, float(t)) for h in hs], 1e-6, 1 - 1e-6)
        ll = float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))
        if ll > best[0]:
            best = (ll, float(t))
    return {"temperature": best[1], "log_lik": best[0], "periods": len(hs)}


def reliability(hs: list[dict[str, Any]], temp: float, bins: int = 5) -> dict[str, Any]:
    """Stated against observed "declared right" in equal-count bins, the calibration slope
    (logistic regression of right on logit stated) and the share stated "unsure" (< 0.5)."""
    p = np.array([p_declared(h, temp) for h in hs])
    y = np.array([h["right"] for h in hs], dtype=np.float64)
    order = np.argsort(p)
    rows = []
    for part in np.array_split(order, bins):
        if part.size:
            rows.append(
                {"n": int(part.size), "stated": float(p[part].mean()), "hit": float(y[part].mean())}
            )
    lp = np.log(np.clip(p, 1e-6, 1 - 1e-6) / np.clip(1 - p, 1e-6, 1))
    a, b = 0.0, 1.0
    for _ in range(50):  # Newton on (intercept, slope)
        mu = 1 / (1 + np.exp(-(a + b * lp)))
        g = np.array([np.sum(y - mu), np.sum((y - mu) * lp)])
        wv = mu * (1 - mu)
        hmat = np.array([[wv.sum(), (wv * lp).sum()], [(wv * lp).sum(), (wv * lp * lp).sum()]])
        try:
            step = np.linalg.solve(hmat, g)
        except np.linalg.LinAlgError:
            break
        a, b = a + float(step[0]), b + float(step[1])
        if np.abs(step).max() < 1e-9:
            break
    return {
        "bins": rows,
        "slope": b,
        "intercept": a,
        "unsure": float(np.mean(p < 0.5)) if p.size else nan,
        "stated_mean": float(p.mean()) if p.size else nan,
        "right_mean": float(y.mean()) if y.size else nan,
    }
