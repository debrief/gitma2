"""A learned proposer inside ``ctl``'s search (development check before any GPU training,
owner 2026-12-01: "start now, in parallel").

``ctl`` searches over histories from two starts, C″'s answer and a start from nothing, under
Annex B's and the broadened prior, pools the candidates and declares at margin 1, quiet
probability 0.01. Here a third start is the learned whole-period model's (spec 016's trained
seeds, unchanged): its direct track with the spans read from its manoeuvre probability, fitted
by the arc model exactly as C″'s start is (``solve_arc`` at the spans, from the track), then the
same evidence search. The evidence still judges every candidate, so a proposal can change the
answer only where it leads to a history the two classical starts did not reach.

Systems per period: ``ctl`` (the two classical starts; equals ``carry.solve_ctl``), and per
model ``u-<model>`` (all three starts pooled: what a proposer can add in accuracy) and
``m-<model>`` (the model's start alone: what it can save in time). Records follow ``run16`` so
``study11`` reads them; each system also stores the best evidence it found, and the union
whether its first candidate came from the model's start.
"""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from tma2.types.generated.tma import SegmentParameters

from .arc import fit_arc, solve_arc
from .bound import period_bound
from .corr import MIN_SHARE, edited, effective, estimate
from .hedge import declared, elimination_path, pool
from .match import cut_flags
from .periods import Period
from .prior import ManoeuvrePrior
from .retest import Problem
from .run import nominal_starts
from .score import row_errors, strata_of, truth_rows
from .search import History, candidate_set, evidence_search
from .systems import solve_systems

MARGIN, QUIET = 1.0, 0.01
KEYS = ("v3", "broad")


def _hist(spans: np.ndarray, kinds: np.ndarray) -> dict[str, Any]:
    return {"spans": np.asarray(spans).tolist(), "kinds": np.asarray(kinds).tolist()}


def _from_track(
    pb: Problem, states: np.ndarray, spans: np.ndarray, prior: Any, settings: dict[str, Any]
) -> list[History]:
    """Every history the search evaluates from the arc fit at ``spans`` started from
    ``states`` (how ``ctl`` uses C″'s answer)."""
    t, ox, oy, z, v, sigma = pb
    f0, _, _ = solve_arc(t, ox, oy, z, v, sigma, spans, states)
    most, steps = int(settings["max_manoeuvres"]), int(settings["steps"])
    return evidence_search(pb, f0.theta, spans, prior, most, steps)[1]


def _from_nothing(pb: Problem, prior: Any, settings: dict[str, Any]) -> list[History]:
    t, ox, oy, z, v, sigma = pb
    none = np.zeros((0, 2))
    b0 = None
    for q0 in nominal_starts(pb):
        f = fit_arc(t, ox, oy, z, v, sigma, none, q0)
        if b0 is None or f.cost < b0.cost:
            b0 = f
    assert b0 is not None
    most, steps = int(settings["max_manoeuvres"]), int(settings["steps"])
    return evidence_search(pb, b0.theta, none, prior, most, steps)[1]


def propose(
    pb: Problem,
    priors: dict[str, Any],
    c_states: np.ndarray,
    spc: np.ndarray,
    settings: dict[str, Any],
    proposals: dict[str, tuple[np.ndarray, np.ndarray]],
) -> tuple[dict[str, Any], dict[str, np.ndarray], dict[str, Any]]:
    """(record per system, declared track per system, the period's start record) for ``ctl``
    and, per proposal (a track [rows, 4] and spans [M, 2]), ``u-<name>`` and ``m-<name>``.
    ``ctl`` here equals ``carry.solve_ctl``."""
    rows = pb[0].shape[0]
    top = int(settings["candidates"])
    pe, _n_edit = edited(pb)
    share_e, tau_e = estimate(pe)
    px = effective(pe, share_e, tau_e) if share_e >= MIN_SHARE else pe
    took: dict[str, float] = {}
    seen: dict[tuple[str, str], list[History]] = {}
    for key in KEYS:
        t0 = time.perf_counter()
        seen[("c2", key)] = (
            _from_track(px, c_states, spc, priors[key], settings)
            if np.isfinite(c_states).all()
            else []
        )
        t1 = time.perf_counter()
        seen[("none", key)] = _from_nothing(px, priors[key], settings)
        t2 = time.perf_counter()
        took[f"c2/{key}"], took[f"none/{key}"] = t1 - t0, t2 - t1
    for m, (direct, spans) in proposals.items():
        for key in KEYS:
            t0 = time.perf_counter()
            seen[(m, key)] = (
                _from_track(px, direct, spans, priors[key], settings)
                if np.isfinite(direct).all()
                else []
            )
            took[f"{m}/{key}"] = time.perf_counter() - t0

    def system(starts: list[str]) -> tuple[dict[str, Any], np.ndarray]:
        # as ``carry._search``: per prior one candidate set over every start's histories, then
        # the priors pooled; ``origin`` names the start a history came from
        origin = {id(h): s for s in starts for key in KEYS for h in seen[(s, key)]}
        sets = [
            [
                (h, f"{origin[id(h)]}/{key}")
                for h, _p in candidate_set([h for s in starts for h in seen[(s, key)]], top)
            ]
            for key in KEYS
        ]
        cands = pool(sets, top)
        spent = sum(took[f"{s}/{key}"] for s in starts for key in KEYS)
        if not cands:
            return {"seconds": round(spent, 2), "failed": True}, np.full((rows, 4), np.nan)
        h0, tag0 = cands[0]
        t0 = time.perf_counter()
        path = elimination_path(px, h0, priors[tag0.split("/")[1]])
        spent += time.perf_counter() - t0
        h = path[declared(path, MARGIN, QUIET)]
        out = {
            **_hist(h.fit.spans, h.kinds),
            "first": _hist(h0.fit.spans, h0.kinds),
            "first_from": tag0,
            "best_evidence": float(h0.evidence),
            "declared_evidence": float(h.evidence),
            "seconds": round(spent, 2),
        }
        return out, h.fit.states

    systems: dict[str, Any] = {}
    tracks: dict[str, np.ndarray] = {}
    systems["ctl"], tracks["ctl"] = system(["c2", "none"])
    for m in proposals:
        systems[f"u-{m}"], tracks[f"u-{m}"] = system(["c2", "none", m])
        systems[f"m-{m}"], tracks[f"m-{m}"] = system([m])
    info = {
        "proposals": {m: {"spans": np.asarray(sp).tolist()} for m, (_d, sp) in proposals.items()},
        "ctl_corr_estimate": [share_e, tau_e, bool(share_e >= MIN_SHARE)],
        "start_seconds": {k: round(v, 2) for k, v in took.items()},
    }
    return systems, tracks, info


def run_shard13(
    periods: list[Period],
    priors: dict[str, ManoeuvrePrior],
    c_params: SegmentParameters,
    c2: dict[str, Any],
    settings: dict[str, Any],
    learned: dict[str, dict[str, np.ndarray]],
) -> tuple[dict[str, np.ndarray], list[dict[str, Any]]]:
    every = int(settings["score_every"])
    res = solve_systems(periods, ["c2-end-nofade"], c_params, c2)
    models = sorted(learned)
    names = ["c2", "ctl", *[f"{p}-{m}" for m in models for p in ("u", "m")]]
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

        proposals: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for m in models:
            arr = learned[m]
            at = np.flatnonzero(arr["ordinal"] == x.ordinal)
            if at.size != 1 or int(arr["rows"][at[0]]) != x.rows:
                raise ValueError(f"period {x.ordinal}: no (or another) period in {m}'s shard")
            direct = arr["learned"][arr["row_period"] == x.ordinal].astype(np.float64)
            spans = arr["spans"][arr["span_period"] == x.ordinal].astype(np.float64).reshape(-1, 2)
            proposals[m] = (direct, spans)
        systems, tracks, info = propose(pb, priors, cc.states, spc, settings, proposals)
        tracks["c2"] = cc.states
        recs.append(
            {
                "ordinal": int(x.ordinal),
                "rows": int(x.rows),
                "seconds_long": float(t[-1]),
                "true": spt.tolist(),
                "true_kinds": kt.tolist(),
                "true_cut": cut_flags(x),
                "c2": {"spans": spc.tolist()},
                **info,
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
