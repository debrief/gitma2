"""One shard of spec 042: ``ctl`` and ``ctl`` under each of prior version 4's repairs, on the
same periods in one job.

Every system is ``ctl2.solve_ctl2`` (``ctl`` line for line, the "start" repair aside) under a
pair of priors (Annex B's and the broadened one) built from ``settings["variants"]``: a name
and its repairs, ``[]`` for version 3 (that system is ``ctl``). Per period the record keeps the
true history (spans, kinds, which are cut by the period's edge), each system's first candidate
and declared history (spans and kinds), its elimination path's counts and evidences, and its
time. Arrays: ``period``, ``bound``, ``stratum``, ``true_range`` and ``err_<system>`` at every
``score_every``-th row.
"""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from tma2.types.generated.tma import SegmentParameters

from .bound import period_bound
from .ctl2 import solve_ctl2
from .match import cut_flags
from .periods import Period
from .prior import ManoeuvrePrior
from .retest import Problem
from .score import row_errors, strata_of, truth_rows
from .systems import solve_systems


def variant_priors(
    ranges: dict[str, Any], broad: dict[str, Any], repairs: list[str]
) -> dict[str, ManoeuvrePrior]:
    """Annex B's and the broadened prior for a variant: version 3 with no repairs, else
    version 4 with exactly these."""
    if not repairs:
        return {
            "v3": ManoeuvrePrior.from_ranges(ranges, 3),
            "broad": ManoeuvrePrior.from_ranges(broad, 3),
        }
    return {
        "v3": ManoeuvrePrior.from_ranges(ranges, 4, repairs=set(repairs)),
        "broad": ManoeuvrePrior.from_ranges(broad, 4, repairs=set(repairs)),
    }


def _hist(spans: np.ndarray, kinds: np.ndarray) -> dict[str, Any]:
    return {"spans": np.asarray(spans).tolist(), "kinds": np.asarray(kinds).tolist()}


def run_shard11(
    periods: list[Period],
    variants: dict[str, dict[str, ManoeuvrePrior]],
    c_params: SegmentParameters,
    c2: dict[str, Any],
    settings: dict[str, Any],
) -> tuple[dict[str, np.ndarray], list[dict[str, Any]]]:
    every = int(settings["score_every"])
    res = solve_systems(periods, ["c2-end-nofade"], c_params, c2)
    names = ["c2", *variants]
    errs: dict[str, list[np.ndarray]] = {s: [] for s in names}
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
        for name, priors in variants.items():
            t0 = time.perf_counter()
            out = solve_ctl2(pb, priors, cc.states, spc, settings)
            took = round(time.perf_counter() - t0, 2)
            if out is None:
                tracks[name] = np.full((x.rows, 4), np.nan)
                systems[name] = {"seconds": took, "failed": True}
                continue
            states, spans, info = out
            tracks[name] = states
            systems[name] = {
                **_hist(spans, info["kinds"]),
                "first": _hist(info["first_spans"], info["first_kinds"]),
                "prior": info["tag"],
                "path_counts": info["path_counts"],
                "path_evidence": info["path_evidence"],
                "path_legs": info["path_legs"],
                "declared": info["declared"],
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
    return arrays, recs
