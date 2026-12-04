"""Spec 046's runner: ``ctl`` (``carry.solve_ctl``, unchanged) with what a statement of its
uncertainty reads stored beside it, so the statement is fitted and scored offline.

Per period: the declared history and up to ``CAND_MAX`` pooled candidates, each with its log
range, course and speed at the scored rows and their Laplace sds (``unc.readout``); every
candidate's and path member's spans, kinds and evidence (with the declaration's quiet
probability); the truth's quantities at the same rows. Slot 0 of the ``q_``/``sd_`` arrays is the
declared history, slots 1.. the candidates in pooled order (NaN where there are fewer).
"""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from tma2.types.generated.tma import SegmentParameters

from .bound import period_bound
from .match import cut_flags
from .periods import Period
from .prior import ManoeuvrePrior
from .retest import Problem
from .score import row_errors, strata_of, truth_rows
from .systems import solve_systems
from .unc import ctl_parts, evidences, readout

CAND_MAX = 10


def _hist(spans: Any, kinds: Any) -> dict[str, Any]:
    return {"spans": np.asarray(spans).tolist(), "kinds": np.asarray(kinds).tolist()}


def statement_parts(
    pb: Problem,
    priors: dict[str, Any],
    c_states: np.ndarray,
    spc: np.ndarray,
    settings: dict[str, Any],
    rows: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, Any]] | None:
    """(declared track [R, 4], q [n, K, 3], sd [n, K, 3], record) for one period, K = 1 +
    ``CAND_MAX``; None when ``ctl`` gives no candidate."""
    parts = ctl_parts(pb, priors, c_states, spc, settings)
    if parts is None:
        return None
    px = parts["px"]
    q = np.full((rows.size, 1 + CAND_MAX, 3), np.nan)
    sd = np.full_like(q, np.nan)
    h = parts["path"][parts["declared"]]
    q[:, 0], sd[:, 0] = readout(px, h, priors[parts["key"]], rows)
    for j, (c, tag) in enumerate(parts["cands"][:CAND_MAX]):
        q[:, 1 + j], sd[:, 1 + j] = readout(px, c, priors[tag.split("/")[1]], rows)
    ev = evidences(parts)
    rec = {
        **_hist(h.fit.spans, h.kinds),
        "declared": int(parts["declared"]),
        "prior": parts["key"],
        "share": parts["share"],
        "cands": [
            {**_hist(c.fit.spans, c.kinds), "tag": tag, "evidence": e}
            for (c, tag), e in zip(parts["cands"], ev["cands"], strict=True)
        ],
        "path": [
            {**_hist(p.fit.spans, p.kinds), "evidence": e}
            for p, e in zip(parts["path"], ev["path"], strict=True)
        ],
    }
    return h.fit.states, q, sd, rec


def truth_quantities(tr: np.ndarray) -> np.ndarray:
    """[R, 3] the truth's log range, course and speed (``truth_rows`` columns)."""
    rng = np.hypot(tr[:, 0] - tr[:, 4], tr[:, 1] - tr[:, 5])
    out: np.ndarray = np.stack([np.log(rng), tr[:, 2], tr[:, 3]], axis=1)
    return out


def run_shard14(
    periods: list[Period],
    priors: dict[str, ManoeuvrePrior],
    c_params: SegmentParameters,
    c2: dict[str, Any],
    settings: dict[str, Any],
) -> tuple[dict[str, np.ndarray], list[dict[str, Any]]]:
    every = int(settings["score_every"])
    res = solve_systems(periods, ["c2-end-nofade"], c_params, c2)
    errs: dict[str, list[np.ndarray]] = {"c2": [], "ctl": []}
    qs, sds, truths = [], [], []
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
        t0 = time.perf_counter()
        out = statement_parts(pb, priors, cc.states, spc, settings, pick)
        took = round(time.perf_counter() - t0, 2)
        if out is None:
            track = np.full((x.rows, 4), np.nan)
            q = np.full((pick.size, 1 + CAND_MAX, 3), np.nan)
            sd = q.copy()
            ctl: dict[str, Any] = {"failed": True, "seconds": took}
        else:
            track, q, sd, ctl = out
            ctl["seconds"] = took
        recs.append(
            {
                "ordinal": int(x.ordinal),
                "rows": int(x.rows),
                "seconds_long": float(t[-1]),
                "true": spt.tolist(),
                "true_kinds": kt.tolist(),
                "true_cut": cut_flags(x),
                "c2": {"spans": spc.tolist()},
                "ctl": ctl,
            }
        )
        qs.append(q.astype(np.float32))
        sds.append(sd.astype(np.float32))
        truths.append(truth_quantities(tr)[pick].astype(np.float32))
        bounds.append(period_bound(x)[pick])
        owner.append(np.full(pick.size, x.ordinal, dtype=np.int64))
        strata.append(strata_of(x, x.rows)[pick])
        ranges.append(np.hypot(tr[:, 0] - tr[:, 4], tr[:, 1] - tr[:, 5])[pick].astype(np.float32))
        errs["c2"].append(row_errors(cc.states, tr)[pick].astype(np.float32))
        errs["ctl"].append(row_errors(track, tr)[pick].astype(np.float32))
    arrays: dict[str, np.ndarray] = {
        "period": np.concatenate(owner),
        "bound": np.concatenate(bounds).astype(np.float32),
        "stratum": np.concatenate(strata),
        "true_range": np.concatenate(ranges),
        "q_ctl": np.concatenate(qs),
        "sd_ctl": np.concatenate(sds),
        "q_true": np.concatenate(truths),
    }
    arrays.update({f"err_{s}": np.concatenate(e) for s, e in errs.items()})
    return arrays, recs
