"""One shard of spec 045: ``ctl`` and ``ctl`` with each error model inside its search, on the
same periods in one job.

Every system is ``ctlr.solve_robust`` under Annex B's and the broadened prior (version 3, as
``ctl``) with the parts named in ``settings["variants"]`` (``[]`` is ``ctl``). Per period the
record keeps the true history, and per system the declared history, the first candidate, the
whole elimination path (spans, kinds, θ, evidence and its parts per member), the error model's
estimates, the bias estimate at the declared history, the lag-one autocorrelation of its
residuals, the share of bearings beyond the Huber constant inside and outside true manoeuvres,
and the time. Arrays at every ``score_every``-th row: ``period``, ``bound``, ``stratum``,
``true_range``, ``err_<system>`` (the declared track, [n, 4]) and ``perr_<system>`` ([n, P, 3]:
range, course and speed errors of each path member, NaN past the path's end), so that any
declaration can be read offline.
"""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from tma2.types.generated.tma import SegmentParameters

from .arc import arc_states
from .bound import period_bound
from .ctlr import solve_robust
from .match import cut_flags
from .periods import Period
from .prior import ManoeuvrePrior
from .retest import Problem
from .robust import HUBER_C
from .score import row_errors, strata_of, truth_rows
from .systems import solve_systems

PATH_MAX = 11  # max_manoeuvres + 1 members at most


def _hist(spans: np.ndarray, kinds: np.ndarray) -> dict[str, Any]:
    return {"spans": np.asarray(spans).tolist(), "kinds": np.asarray(kinds).tolist()}


def _beyond(pb: Problem, states: np.ndarray, sigma: float, spt: np.ndarray) -> dict[str, Any]:
    """Shares of valid bearings whose plain residual is beyond the Huber constant, inside and
    outside the true manoeuvres."""
    t, ox, oy, z, v, _s = pb
    ok = v.astype(bool)
    b = np.arctan2(states[:, 0] - ox, states[:, 1] - oy)
    r = np.abs((z - b + np.pi) % (2 * np.pi) - np.pi) / sigma
    inside = np.zeros(t.size, dtype=bool)
    for a, e in spt:
        inside |= (t >= a) & (t <= e)
    out: dict[str, Any] = {}
    for name, m in (("inside", ok & inside), ("outside", ok & ~inside)):
        n = int(m.sum())
        out[name] = {"bearings": n, "beyond": int((r[m] > HUBER_C).sum())}
    return out


def run_shard12(
    periods: list[Period],
    priors: dict[str, ManoeuvrePrior],
    variants: dict[str, list[str]],
    c_params: SegmentParameters,
    c2: dict[str, Any],
    settings: dict[str, Any],
) -> tuple[dict[str, np.ndarray], list[dict[str, Any]]]:
    every = int(settings["score_every"])
    res = solve_systems(periods, ["c2-end-nofade"], c_params, c2)
    names = ["c2", *variants]
    errs: dict[str, list[np.ndarray]] = {s: [] for s in names}
    perrs: dict[str, list[np.ndarray]] = {s: [] for s in variants}
    bounds, owner, strata, ranges, recs = [], [], [], [], []
    for i, x in enumerate(periods):
        a, b = x.first, x.first + x.rows
        t = x.own[a:b, 0].astype(np.float64) - float(x.own[a, 0])
        ox, oy = x.own[a:b, 1].astype(np.float64), x.own[a:b, 2].astype(np.float64)
        z, v = x.obs[a:b, 1].astype(np.float64), x.obs[a:b, 2] != 0
        sigma = float(x.meta["parameters"]["noise_sigma_rad"])
        pb: Problem = (t, ox, oy, z, v, sigma)
        tr = truth_rows(x)
        pick = np.arange(0, x.rows, every)
        cc = res["c2-end-nofade"][i]
        sp = [s for s in x.spans() if s["end_index"] > s["start_index"]]
        spt = np.array(
            [[t[max(s["start_index"] - 1, 0)], t[s["end_index"]]] for s in sp], dtype=np.float64
        ).reshape(-1, 2)
        kt = np.array(
            [[s["kind"] in ("course", "both"), s["kind"] in ("speed", "both")] for s in sp],
            dtype=bool,
        ).reshape(-1, 2)
        spc = np.array(
            [[t[max(p - 1, 0)], t[q]] for p, q in cc.transitions if q > p], dtype=np.float64
        ).reshape(-1, 2)
        tracks: dict[str, np.ndarray] = {"c2": cc.states}
        systems: dict[str, Any] = {}
        for name, parts in variants.items():
            t0 = time.perf_counter()
            out = solve_robust(pb, priors, cc.states, spc, settings, frozenset(parts))
            took = round(time.perf_counter() - t0, 2)
            pe = np.full((pick.size, PATH_MAX, 3), np.nan, dtype=np.float32)
            if out is None:
                tracks[name] = np.full((x.rows, 4), np.nan)
                systems[name] = {"seconds": took, "failed": True}
                perrs[name].append(pe)
                continue
            states, spans, info = out
            tracks[name] = states
            for j, st in enumerate(info.pop("path_states")[:PATH_MAX]):
                pe[:, j, :] = row_errors(st, tr)[pick, :3]
            perrs[name].append(pe)
            h = info["path"][info["declared"]]
            fitted = arc_states(np.asarray(h["theta"]), t, np.asarray(h["spans"]).reshape(-1, 2))
            systems[name] = {
                **_hist(spans, info["kinds"]),
                "first": _hist(info["first_spans"], info["first_kinds"]),
                "prior": info["tag"],
                "declared": info["declared"],
                "path": info["path"],
                "model": info["model"],
                "bias": info["bias"],
                "lag_one": info["lag_one"],
                "beyond": _beyond(pb, fitted, sigma, spt),
                "seconds": took,
            }
        recs.append(
            {
                "ordinal": int(x.ordinal),
                "rows": int(x.rows),
                "seconds_long": float(t[-1]),
                "true": spt.tolist(),
                "true_kinds": kt.tolist(),
                "true_cut": cut_flags(x),
                "c2": {"spans": spc.tolist()},
                "systems": systems,
            }
        )
        bounds.append(period_bound(x)[pick])
        owner.append(np.full(pick.size, x.ordinal, dtype=np.int64))
        strata.append(strata_of(x, x.rows)[pick])
        ranges.append(np.hypot(tr[:, 0] - tr[:, 4], tr[:, 1] - tr[:, 5])[pick].astype(np.float32))
        for s in names:
            errs[s].append(row_errors(tracks[s], tr)[pick].astype(np.float32))
    arrays: dict[str, np.ndarray] = {
        "period": np.concatenate(owner),
        "bound": np.concatenate(bounds).astype(np.float32),
        "stratum": np.concatenate(strata),
        "true_range": np.concatenate(ranges),
    }
    arrays.update({f"err_{s}": np.concatenate(e) for s, e in errs.items()})
    arrays.update({f"perr_{s}": np.concatenate(e) for s, e in perrs.items()})
    return arrays, recs
