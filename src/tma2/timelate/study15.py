"""Spec 047 development reading of ``run15`` records: each policy's error against the advice's,
paired per period (ratio > 1: the advice is better), at the leg's end and as the median over the
leg, in range, course and speed, with a period bootstrap."""

from __future__ import annotations

from typing import Any

import numpy as np

PAIRS = (
    ("lead-lag", "advice-turn"),
    ("lead-lag-size", "advice-turn"),
    ("random", "advice-turn"),
    ("scripted", "advice-turn"),
    ("hold", "advice-turn"),
    ("hold", "advice-full"),
    ("lead-lag", "hold"),
)
POLICIES = (
    "advice-turn",
    "advice-full",
    "hold",
    "scripted",
    "lead-lag",
    "lead-lag-size",
    "random",
)
QUANTITIES = ("range", "course", "speed")
FLOOR = (1e-4, 0.01, 0.01)  # range fraction, degrees, knots: keeps a ratio finite


def _err(rec: dict[str, Any], policy: str, at: str, q: int) -> float:
    c = rec["continuations"].get(rec["policies"][policy], {})
    if c.get("failed") or at not in c:
        return float("nan")
    return float(c[at][q])


def ratio_stats(lr: np.ndarray, reps: int = 2000, seed: int = 47) -> dict[str, Any]:
    """Geometric mean of per-period ratios with a period bootstrap, the median, shares."""
    lr = lr[np.isfinite(lr)]
    if lr.size == 0:
        return {"n": 0}
    rng = np.random.default_rng(seed)
    boots = [float(np.mean(lr[rng.integers(0, lr.size, lr.size)])) for _ in range(reps)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {
        "n": int(lr.size),
        "ratio": float(np.exp(lr.mean())),
        "ci": [float(np.exp(lo)), float(np.exp(hi))],
        "median": float(np.exp(np.median(lr))),
        "advice_better": float(np.mean(lr > 0)),
        "ties": float(np.mean(lr == 0)),
        "twice_as_good": float(np.mean(lr > np.log(2))),
        "twice_as_bad": float(np.mean(lr < -np.log(2))),
    }


def read_split15(recs: list[dict[str, Any]], select: Any = None) -> dict[str, Any]:
    done = [r for r in recs if "continuations" in r and (select is None or select(r))]
    out: dict[str, Any] = {
        "periods": len(recs),
        "decided": len(done),
        "skipped": sum(1 for r in recs if r.get("skipped")),
        "failed": sum(1 for r in recs if r.get("failed")),
        "choices": {},
        "ratios": {},
        "medians": {},
    }
    for pol in ("advice-turn", "advice-full", "lead-lag", "lead-lag-size", "random"):
        names = [r["policies"][pol] for r in done]
        out["choices"][pol] = {n: names.count(n) for n in sorted(set(names))}
    out["advice_is_lead_lag"] = (
        float(np.mean([r["policies"]["advice-turn"] == r["policies"]["lead-lag"] for r in done]))
        if done
        else None
    )
    for at in ("end", "leg_median", "decision"):
        for qi, q in enumerate(QUANTITIES):
            for pol in POLICIES:
                e = np.array([_err(r, pol, at, qi) for r in done])
                out["medians"][f"{pol}/{at}/{q}"] = (
                    float(np.nanmedian(e)) if np.isfinite(e).any() else None
                )
            for a, b in PAIRS:
                ea = np.array([_err(r, a, at, qi) for r in done]) + FLOOR[qi]
                eb = np.array([_err(r, b, at, qi) for r in done]) + FLOOR[qi]
                out["ratios"][f"{a}/{b}/{at}/{q}"] = ratio_stats(np.log(ea / eb))
    return out
