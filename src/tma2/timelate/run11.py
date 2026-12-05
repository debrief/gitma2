"""One shard of spec 052: ``run4``'s systems unchanged (``ctl`` among them), the IMM and EKF as
tracks, and ``ctl-w-k<K>`` (``ctl`` with wander integrated out of the bearings' likelihood,
``timelate.wander``) for each intensity in ``settings["wander_k"]``.

Per period the record gains each ``ctl-w`` variant's declared history, its time and its note
(rank of the wander factor, log det Σ's wander part, C″ rows used for the reference track),
and the time of ``ctl``'s own declared search (``run4`` keeps it under ``seconds``).
"""

from __future__ import annotations

import time
from typing import Any

import numpy as np

from tma2.references.ekf import ekf_predict
from tma2.references.imm import ImmParams, imm_predict
from tma2.types.generated.tma import SegmentParameters

from .periods import Period
from .points import fixed_points
from .prior import ManoeuvrePrior
from .retest import Problem
from .run import _filter_track
from .run4 import run_shard4
from .score import row_errors, truth_rows
from .systems import POINT_ROWS, solve_systems
from .wander import WanderModel, solve_ctl_w


def wander_names(settings: dict[str, Any]) -> list[str]:
    ks = [f"ctl-w-k{float(k):g}" for k in settings["wander_k"]]
    if settings.get("wander_mean"):  # each with the wander's posterior mean in its track too
        ks += [f"{n}-m" for n in ks]
    return ks + ["imm", "ekf"]


def run_shard11(
    periods: list[Period],
    priors: dict[str, ManoeuvrePrior],
    c_params: SegmentParameters,
    c2: dict[str, Any],
    settings: dict[str, Any],
    imm: ImmParams,
    ekf: tuple[float, float, float],
    model: WanderModel,
) -> tuple[dict[str, np.ndarray], list[dict[str, Any]]]:
    """``model``: the wander covariance (its ``k`` is replaced by each of ``wander_k``)."""
    arrays, recs = run_shard4(periods, priors, c_params, c2, settings)
    every = int(settings["score_every"])
    ks = [float(k) for k in settings["wander_k"]]
    names = wander_names(settings)
    res = solve_systems(periods, ["c2-end-nofade"], c_params, c2)
    errs: dict[str, list[np.ndarray]] = {s: [] for s in names}
    for i, (x, rec) in enumerate(zip(periods, recs, strict=True)):
        a, b = x.first, x.first + x.rows
        t = x.own[a:b, 0].astype(np.float64) - float(x.own[a, 0])
        ox, oy = x.own[a:b, 1].astype(np.float64), x.own[a:b, 2].astype(np.float64)
        z, v = x.obs[a:b, 1].astype(np.float64), x.obs[a:b, 2] != 0
        sigma = float(x.meta["parameters"]["noise_sigma_rad"])
        pb: Problem = (t, ox, oy, z, v, sigma)
        tr = truth_rows(x)
        pick = np.arange(0, x.rows, every)
        nan = np.full((x.rows, 4), np.nan)
        tracks: dict[str, np.ndarray] = {s: nan for s in names}
        took: dict[str, float] = {}
        notes: dict[str, Any] = {}
        cc = res["c2-end-nofade"][i]
        spc = np.array(
            [[t[max(p - 1, 0)], t[q]] for p, q in cc.transitions if q > p], dtype=np.float64
        ).reshape(-1, 2)
        for k in ks:
            name = f"ctl-w-k{k:g}"
            m = WanderModel(
                model.course_sd_rad, model.course_t_s, model.speed_sd, model.speed_t_s, k
            )
            t0 = time.perf_counter()
            out, note = solve_ctl_w(pb, priors, cc.states, spc, settings, m)
            took[name] = time.perf_counter() - t0
            mean = note.pop("_mean_track", None)
            notes[name] = note
            if out is not None:
                tracks[name] = out[0]
                rec["histories"][name] = {"spans": out[1].tolist()}
                if f"{name}-m" in tracks and mean is not None:
                    tracks[f"{name}-m"] = mean
                    rec["histories"][f"{name}-m"] = {"spans": out[1].tolist()}
        pts = fixed_points(x, POINT_ROWS).data
        tracks["imm"] = _filter_track(imm_predict(pts, imm)["rows"], pts.zig_index + 1, x.rows)
        tracks["ekf"] = _filter_track(ekf_predict(pts, *ekf)["rows"], pts.zig_index + 1, x.rows)
        rec["seconds"].update({k: round(float(s), 2) for k, s in took.items()})
        rec["wander"] = notes
        for s in names:
            errs[s].append(row_errors(tracks[s], tr)[pick].astype(np.float32))
    arrays.update({f"err_{s}": np.concatenate(e) for s, e in errs.items()})
    return arrays, recs
