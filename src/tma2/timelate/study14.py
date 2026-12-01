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


# --- the registered statement (frozen fit) and its readings --------------------------------


def logit(p: np.ndarray) -> np.ndarray:
    q = np.clip(p, 1e-6, 1 - 1e-6)
    out: np.ndarray = np.log(q / (1 - q))
    return out


def fit_recalibration(hs: list[dict[str, Any]], temp: float) -> dict[str, float]:
    """Logistic recalibration of the declared history's probability: P = σ(c0 + c1·logit p)."""
    r = reliability(hs, temp)
    return {"c0": float(r["intercept"]), "c1": float(r["slope"])}


def stated_p(h: dict[str, Any], frozen: dict[str, Any]) -> float:
    """The stated probability that the declared history is right."""
    p = p_declared(h, float(frozen["temperature"]))
    z = frozen["recalibration"]["c0"] + frozen["recalibration"]["c1"] * float(logit(np.array(p)))
    return float(1 / (1 + np.exp(-z)))


def _boot(
    values: np.ndarray, weights: np.ndarray, reps: int, rng: np.random.Generator
) -> list[float]:
    """Period-bootstrap 95% interval of Σ values / Σ weights over periods."""
    if values.size == 0 or weights.sum() == 0:
        return [nan, nan]
    idx = rng.integers(0, values.size, (reps, values.size))
    bs = values[idx].sum(1) / np.maximum(weights[idx].sum(1), 1e-12)
    return [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))]


def _ratio_stats(r: np.ndarray, reps: int, rng: np.random.Generator) -> dict[str, Any]:
    """Paired per-period ratios (higher is better for the statement): geometric mean with a
    period-bootstrap interval, median per-period ratio, shares better, twice as good, twice as
    bad, the period count, and the geometric mean trimmed 10% at both ends."""
    r = r[np.isfinite(r) & (r > 0)]
    if r.size == 0:
        return {"periods": 0}
    lr = np.log(r)
    idx = rng.integers(0, lr.size, (reps, lr.size))
    bs = lr[idx].mean(1)
    lo, hi = np.quantile(lr, [0.1, 0.9])
    mid = lr[(lr >= lo) & (lr <= hi)]
    return {
        "geometric_mean": float(np.exp(lr.mean())),
        "lo": float(np.exp(np.quantile(bs, 0.025))),
        "hi": float(np.exp(np.quantile(bs, 0.975))),
        "median_period_ratio": float(np.median(r)),
        "share_better": float(np.mean(r > 1)),
        "share_2x_better": float(np.mean(r >= 2)),
        "share_2x_worse": float(np.mean(r <= 0.5)),
        "trim_both_10": float(np.exp(mid.mean())) if mid.size else nan,
        "periods": int(r.size),
    }


def read_intervals(
    x: dict[str, np.ndarray],
    frozen: dict[str, Any],
    mask: np.ndarray,
    reps: int = 2000,
    seed: int = 0,
) -> dict[str, Any]:
    """Per quantity on rows ``mask``: coverage of the stated 90% interval with a period
    bootstrap, the median normalised squared error, the undetermined share (course), the mean
    half-width and the paired per-period interval-score ratio constant ÷ statement."""
    rng = np.random.default_rng(seed)
    per = x["period"]
    out: dict[str, Any] = {}
    for k, name in enumerate(NAMES):
        sc = frozen["scales"][name]
        e, s0, sb = x["err"][:, k], x["sd0"][:, k], x["sb"][:, k]
        sd = stated(s0, sb, sc["a"], sc["b"])
        ok = mask & np.isfinite(e) & np.isfinite(sd)
        h = Z90 * sd
        und = (h > UNDETERMINED) if name == "course" else np.zeros(h.size, dtype=bool)
        det = ok & ~und
        cov = np.abs(e) <= h
        z2 = (e / sd) ** 2
        ords = np.unique(per[ok])
        hits = np.array([np.sum(cov[det & (per == o)]) for o in ords], dtype=np.float64)
        rows = np.array([np.sum(det & (per == o)) for o in ords], dtype=np.float64)
        hs = np.where(und, np.pi, h)
        isc = interval_score(np.where(ok, e, 0.0), np.where(ok, hs, 0.0))
        icon = interval_score(np.where(ok, e, 0.0), np.full(e.size, sc["constant"]))
        ratio = np.array([icon[ok & (per == o)].mean() / isc[ok & (per == o)].mean() for o in ords])
        out[name] = {
            "rows": int(ok.sum()),
            "determined_rows": int(det.sum()),
            "periods": int(ords.size),
            "undetermined": float(und[ok].mean()) if ok.any() else nan,
            "coverage": float(cov[det].mean()) if det.any() else nan,
            "coverage_ci": _boot(hits, rows, reps, rng),
            "median_nse": float(np.median(z2[det])) if det.any() else nan,
            "half_width_median": float(np.median(h[det])) if det.any() else nan,
            "constant_over_statement": _ratio_stats(ratio, reps, rng),
        }
    return out


def read_history(
    hs: list[dict[str, Any]], frozen: dict[str, Any], reps: int = 2000, seed: int = 0
) -> dict[str, Any]:
    """The stated probability of the declared history against how often it is right: means,
    their difference (observed − stated) with a period bootstrap, bins, slope, unsure share."""
    if not hs:
        return {"periods": 0}
    rng = np.random.default_rng(seed)
    p = np.array([stated_p(h, frozen) for h in hs])
    y = np.array([h["right"] for h in hs], dtype=np.float64)
    idx = rng.integers(0, p.size, (reps, p.size))
    d = (y[idx] - p[idx]).mean(1)
    ratio = y[idx].mean(1) / np.maximum(p[idx].mean(1), 1e-12)
    order = np.argsort(p)
    bins = [
        {"n": int(b.size), "stated": float(p[b].mean()), "hit": float(y[b].mean())}
        for b in np.array_split(order, 5)
        if b.size
    ]
    lp = logit(p)
    a, s = 0.0, 1.0
    for _ in range(50):
        mu = 1 / (1 + np.exp(-(a + s * lp)))
        g = np.array([np.sum(y - mu), np.sum((y - mu) * lp)])
        w = mu * (1 - mu)
        hm = np.array([[w.sum(), (w * lp).sum()], [(w * lp).sum(), (w * lp * lp).sum()]])
        try:
            st = np.linalg.solve(hm, g)
        except np.linalg.LinAlgError:
            break
        a, s = a + float(st[0]), s + float(st[1])
        if np.abs(st).max() < 1e-9:
            break
    return {
        "periods": int(p.size),
        "stated_mean": float(p.mean()),
        "right_mean": float(y.mean()),
        "difference": float((y - p).mean()),
        "difference_ci": [float(np.quantile(d, 0.025)), float(np.quantile(d, 0.975))],
        "right_over_stated": float(y.mean() / p.mean()),
        "right_over_stated_ci": [
            float(np.quantile(ratio, 0.025)),
            float(np.quantile(ratio, 0.975)),
        ],
        "slope": s,
        "intercept": a,
        "unsure": float(np.mean(p < 0.5)),
        "bins": bins,
        "by_true_manoeuvres": {
            str(m): {
                "n": int(sum(1 for h in hs if min(h["manoeuvres"], 3) == m)),
                "stated": float(
                    np.mean(
                        [pi for pi, h in zip(p, hs, strict=True) if min(h["manoeuvres"], 3) == m]
                    )
                ),
                "right": float(np.mean([h["right"] for h in hs if min(h["manoeuvres"], 3) == m])),
            }
            for m in range(4)
            if any(min(h["manoeuvres"], 3) == m for h in hs)
        },
    }


def study_split14(
    arr: dict[str, np.ndarray], recs: list[dict[str, Any]], frozen: dict[str, Any]
) -> dict[str, Any]:
    """Every reading of one split under the frozen statement: intervals overall, by thirds of
    the range bound (frozen cut points), by declared history right or wrong; history
    probability; failed periods counted beside (as uncovered in an all-periods reading)."""
    x = period_inputs(arr, recs, float(frozen["temperature"]))
    bound = arr["bound"][:, 0].astype(np.float64) if arr["bound"].ndim > 1 else arr["bound"]
    third = np.digitize(bound, np.asarray(frozen["bound_cuts"], dtype=np.float64))
    hs = history_rows(recs)
    right = {h["ordinal"]: h["right"] for h in hs}
    rr = np.array([right.get(int(o), False) for o in x["period"]])
    allr = np.ones(rr.size, dtype=bool)
    failed = [r["ordinal"] for r in recs if r["ctl"].get("failed")]
    return {
        "periods": len(recs),
        "failed": len(failed),
        "intervals": read_intervals(x, frozen, allr),
        "by_bound": {
            n: read_intervals(x, frozen, third == j)
            for j, n in enumerate(("tight", "middle", "loose"))
        },
        "declared_right": read_intervals(x, frozen, rr),
        "declared_wrong": read_intervals(x, frozen, ~rr),
        "history": read_history(hs, frozen),
    }


def rule14(reading: dict[str, Any], rule: dict[str, Any]) -> dict[str, Any]:
    """The registered rule on the deciding split: per quantity, coverage's interval wholly
    inside the band and the interval score's ratio constant ÷ statement wholly above 1; the
    history probability's right ÷ stated (means over periods) wholly inside ``history_band``."""
    r = reading[rule["split"]]
    lo_b, hi_b = rule["coverage_band"]
    out: dict[str, Any] = {"split": rule["split"], "clauses": {}}
    for name in NAMES:
        iv = r["intervals"][name]
        lo, hi = iv["coverage_ci"]
        ratio = iv["constant_over_statement"]
        out["clauses"][f"coverage_{name}"] = bool(lo >= lo_b and hi <= hi_b)
        out["clauses"][f"score_{name}"] = bool(ratio.get("lo", nan) > 1.0)
    d_lo, d_hi = r["history"]["right_over_stated_ci"]
    h_lo, h_hi = rule["history_band"]
    out["clauses"]["history"] = bool(d_lo >= h_lo and d_hi <= h_hi)
    out["shown"] = {
        "range": out["clauses"]["coverage_range"] and out["clauses"]["score_range"],
        "speed": out["clauses"]["coverage_speed"] and out["clauses"]["score_speed"],
        "course": out["clauses"]["coverage_course"] and out["clauses"]["score_course"],
        "history": out["clauses"]["history"],
    }
    return out
