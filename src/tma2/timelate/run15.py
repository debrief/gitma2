"""Spec 047 development runner: ``ctl`` on a period's history, the advice it gives, and ``ctl``
again on each policy's continuation (``advice.continue_period``), all policies sharing one
bearing-noise draw.

Per period: the history's declared track and pooled candidates (as spec 046's ``run14``
records); each menu leg's score (``advice.leg_scores``, candidates weighted at spec 046's frozen
temperature); then for each distinct leg among the policies (advice over turns only, advice with
hold, hold, the scripted leg, lead-lag, a random turn) ``ctl``'s declared track on the continued
period and its errors at the decision row, over the leg and at its end.
"""

from __future__ import annotations

import math
import time
from typing import Any

import numpy as np

from tma2.types.generated.tma import SegmentParameters

from .advice import (
    Leg,
    continue_period,
    decision_rows,
    lead_lag,
    leg_scores,
    menu,
    random_leg,
)
from .match import cut_flags, same_history
from .periods import Period
from .prior import ManoeuvrePrior
from .retest import Problem
from .score import row_errors, truth_rows
from .systems import solve_systems
from .unc import ctl_parts, evidences

LEG_ROWS = 240  # 20 min at 5 s
MIN_ROWS = 240  # at least 20 min of history
POLICIES = (
    "advice-turn",
    "advice-full",
    "hold",
    "scripted",
    "lead-lag",
    "lead-lag-size",
    "random",
)
TOL = 120.0


def _problem(x: Period) -> Problem:
    a, b = x.first, x.first + x.rows
    t = x.own[a:b, 0].astype(np.float64) - float(x.own[a, 0])
    ox, oy = x.own[a:b, 1].astype(np.float64), x.own[a:b, 2].astype(np.float64)
    z, v = x.obs[a:b, 1].astype(np.float64), x.obs[a:b, 2] != 0
    return (t, ox, oy, z, v, float(x.meta["parameters"]["noise_sigma_rad"]))


def _spc(x: Period, cc: Any) -> np.ndarray:
    t = _problem(x)[0]
    return np.array(
        [[t[max(p - 1, 0)], t[q]] for p, q in cc.transitions if q > p], dtype=np.float64
    ).reshape(-1, 2)


def _true_spans(x: Period) -> np.ndarray:
    t = _problem(x)[0]
    sp = [s for s in x.spans() if s["end_index"] > s["start_index"]]
    return np.array(
        [[t[max(s["start_index"] - 1, 0)], t[s["end_index"]]] for s in sp], dtype=np.float64
    ).reshape(-1, 2)


def _solve(
    xs: list[Period],
    priors: dict[str, ManoeuvrePrior],
    c_params: SegmentParameters,
    c2: dict[str, Any],
    settings: dict[str, Any],
) -> list[tuple[dict[str, Any] | None, float]]:
    res = solve_systems(xs, ["c2-end-nofade"], c_params, c2)["c2-end-nofade"]
    out = []
    for x, cc in zip(xs, res, strict=True):
        t0 = time.perf_counter()
        parts = ctl_parts(_problem(x), priors, cc.states, _spc(x, cc), settings)
        out.append((parts, round(time.perf_counter() - t0, 2)))
    return out


def _errs(track: np.ndarray, x: Period, rows: np.ndarray) -> list[list[float]]:
    e = row_errors(track, truth_rows(x))[rows][:, :3]
    return [[float(v) for v in r] for r in e]


def _summary(track: np.ndarray, x: Period, d: int) -> dict[str, Any]:
    """Errors (range fraction, course degrees, speed knots) at the decision row, at the leg's
    end, and their medians over the leg's rows."""
    e = row_errors(track, truth_rows(x))[:, :3]
    leg = e[d:]
    return {
        "decision": [float(v) for v in e[d - 1]],
        "end": [float(v) for v in e[-1]],
        "leg_median": [float(v) for v in np.nanmedian(leg, axis=0)]
        if np.isfinite(leg).any()
        else [float("nan")] * 3,
    }


def run_shard15(
    periods: list[Period],
    priors: dict[str, ManoeuvrePrior],
    c_params: SegmentParameters,
    c2: dict[str, Any],
    settings: dict[str, Any],
) -> tuple[dict[str, np.ndarray], list[dict[str, Any]]]:
    temp = float(settings["temperature"])
    leg_rows = int(settings.get("leg_rows", LEG_ROWS))
    min_rows = int(settings.get("min_rows", MIN_ROWS))
    recs: list[dict[str, Any]] = []
    for x in periods:
        d = decision_rows(x, leg_rows, min_rows)
        if d is None:
            recs.append({"ordinal": int(x.ordinal), "skipped": "too short"})
            continue
        hist = Period(x.ordinal, x.meta, x.own, x.tgt, x.obs, x.first, d, x.dt)
        ((parts, took),) = _solve([hist], priors, c_params, c2, settings)
        rec: dict[str, Any] = {
            "ordinal": int(x.ordinal),
            "decision_rows": int(d),
            "leg_rows": leg_rows,
            "history_seconds": took,
        }
        if parts is None:
            rec["failed"] = True
            recs.append(rec)
            continue
        h = parts["path"][parts["declared"]]
        ev = np.array(evidences(parts)["cands"], dtype=np.float64)
        w = np.exp((ev - ev.max()) / temp)
        w /= w.sum()
        states = [h.fit.states] + [c.fit.states for c, _tag in parts["cands"]]
        weights = np.concatenate([[0.0], w])
        full = menu(hold=True)
        scores = leg_scores(hist, d, states, weights, full, leg_rows)
        turns = [lg for lg in full if lg.name != "hold"]
        pick: dict[str, Leg] = {
            "advice-turn": max(turns, key=lambda lg: scores[lg.name]["score"]),
            "advice-full": max(full, key=lambda lg: scores[lg.name]["score"]),
            "hold": Leg("hold", 0.0),
            "scripted": Leg("scripted", None),
            "lead-lag": lead_lag(hist, d, h.fit.states),
            "random": random_leg(x),
        }
        # lead-lag's side at the advice's turn size: separates the side from the size
        size = abs(pick["advice-turn"].delta or 0.0)
        side = math.copysign(1.0, pick["lead-lag"].delta or 1.0)
        pick["lead-lag-size"] = Leg(f"turn{round(math.degrees(side * size)):+d}", side * size)
        tr = truth_rows(hist)
        rec.update(
            {
                "history": {
                    "spans": np.asarray(h.fit.spans).tolist(),
                    "kinds": np.asarray(h.kinds).tolist(),
                    "true": _true_spans(hist).tolist(),
                    "true_cut": cut_flags(hist),
                    "right": bool(
                        same_history(_true_spans(hist), h.fit.spans, TOL, cut_flags(hist))
                    ),
                    "n_cands": len(parts["cands"]),
                    "weights": w.tolist(),
                    "errors_end": _errs(h.fit.states, hist, np.array([d - 1])),
                    "true_range_end": float(np.hypot(tr[-1, 0] - tr[-1, 4], tr[-1, 1] - tr[-1, 5])),
                },
                "scores": scores,
                "policies": {k: v.name for k, v in pick.items()},
            }
        )
        legs: dict[str, Leg] = {}
        for lg in pick.values():
            key = "scripted" if lg.delta is None else f"{lg.delta:.6f}"
            legs.setdefault(key, lg)
        conts = {k: continue_period(x, d, lg, leg_rows) for k, lg in legs.items()}
        solved = _solve(list(conts.values()), priors, c_params, c2, settings)
        out: dict[str, Any] = {}
        for (k, xc), (pc, tc) in zip(conts.items(), solved, strict=True):
            lg = legs[k]
            if pc is None:
                out[lg.name] = {"failed": True, "seconds": tc}
                continue
            hc = pc["path"][pc["declared"]]
            out[lg.name] = {
                **_summary(hc.fit.states, xc, d),
                "spans": np.asarray(hc.fit.spans).tolist(),
                "kinds": np.asarray(hc.kinds).tolist(),
                "true": _true_spans(xc).tolist(),
                "right": bool(same_history(_true_spans(xc), hc.fit.spans, TOL, cut_flags(xc))),
                "seconds": tc,
            }
        rec["continuations"] = out
        recs.append(rec)
    arrays = {"period": np.array([r["ordinal"] for r in recs], dtype=np.int64)}
    return arrays, recs
