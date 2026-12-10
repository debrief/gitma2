"""ctl-x development read (overnight 2026-12-09; protocol experiments/20261209-ctlx-dev/protocol.md).

Spent data only: spec 049 validation days (seed 382, `real-val` stride 12, its Annex B twins).
One CI job = one shard of 10 ordinals of one kind. C″ is solved once for the shard (as spec
049's runs chunk it); then every system runs on every period in a pool of worker processes.

Usage (tl12-evidence.yml's calling convention): ctlx_dev.py KIND JOB OUT.json
  KIND real|twin; JOB = shard index (ordinals 10*JOB .. 10*JOB+9).
Systems: ctl (and the wander posterior-mean read-out on ctl's own track, per wander setting),
ctl-x-3600, ctl-x-7200, ctl-x-3600-nolog. Errors stored per scored row: relative range,
course (deg), speed (kt).
"""

from __future__ import annotations

import json
import os
import sys
import time
from multiprocessing import get_context
from pathlib import Path

import numpy as np

PLAN = "configs/timelate/tl-r-a.json"
ENGAGE = "configs/real/engage-val.json"
WANDERS = {
    "x3600": dict(course_sd_rad=0.1, speed_sd=0.0, knot_s=3600.0, logdet=True),
    "x7200": dict(course_sd_rad=0.1, speed_sd=0.0, knot_s=7200.0, logdet=True),
    "x3600-nolog": dict(course_sd_rad=0.1, speed_sd=0.0, knot_s=3600.0, logdet=False),
}

_G: dict = {}


def _setup() -> None:
    import torch

    from tma2.timelate.prior import ManoeuvrePrior

    torch.set_default_dtype(torch.float64)
    torch.set_num_threads(1)
    plan = json.loads(Path(PLAN).read_text())
    _G["settings"] = plan["settings"]
    _G["priors"] = {
        "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
        "broad": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior_broad"]).read_text()), 3),
    }
    _G["plan"] = plan


def build(kind: str, start: int, count: int) -> list:
    """``realnf``: the real periods with the same noise draws times 0 (the solver's stated
    sigma unchanged)."""
    from tma2.real.split import periods as real_periods

    ecfg = json.loads(Path(ENGAGE).read_text())
    sigma = float(ecfg["noise_sigma_rad"])
    rr = json.loads(Path(ecfg["target_ranges"]).read_text())
    if kind == "realnf":
        ecfg = {**ecfg, "noise_sigma_rad": 0.0}
    ps = real_periods(
        "validation", "twin" if kind == "twin" else "real", start, count, ecfg, rr, 12
    )
    for p in ps:
        p.meta["parameters"]["noise_sigma_rad"] = sigma
    return ps


def _task(args: tuple) -> dict:
    """One system on one period: (name, pb, c_states, spc, truth, pick)."""
    from tma2.timelate.carry import solve_ctl
    from tma2.timelate.cwander import Wander, control_problem, explicit, with_mean
    from tma2.timelate.score import row_errors

    if not _G:
        _setup()
    name, pb, c_states, spc, truth, pick, forced = args
    if forced is not None:  # noise-free kind: ctl's correlation decision is the noisy run's
        from tma2.timelate import carry, cwander

        carry.estimate = cwander.estimate = lambda _pb: forced
    t0 = time.perf_counter()
    out: dict = {"system": name}
    if name == "ctl":
        res = solve_ctl(pb, _G["priors"], c_states, spc, _G["settings"])
    else:
        with explicit(Wander(**WANDERS[name])):
            res = solve_ctl(pb, _G["priors"], c_states, spc, _G["settings"])
    out["seconds"] = time.perf_counter() - t0

    def errs(st: np.ndarray) -> list:
        e = row_errors(st, truth)[pick, :3]
        return np.where(np.isfinite(e), e, np.nan).round(6).tolist()

    if res is None:
        out["err"] = None
        return out
    st, spans = res
    out["spans"] = np.asarray(spans).tolist()
    out["err"] = errs(st)
    px = control_problem(pb)
    if name == "ctl":
        for k in ("x3600", "x7200"):
            out[f"err_mean_{k}"] = errs(with_mean(px, st, Wander(**WANDERS[k])))
    else:
        out["err_mean"] = errs(with_mean(px, st, Wander(**WANDERS[name])))
    return out


def main() -> None:
    kind, job, dest = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
    _setup()
    from tma2.timelate.score import truth_rows
    from tma2.timelate.systems import c_parameters, solve_systems

    settings = _G["settings"]
    every = int(settings["score_every"])
    ecfg = json.loads(Path(ENGAGE).read_text())
    sigma = float(ecfg["noise_sigma_rad"])
    count = int(os.environ.get("CTLX_COUNT", "10"))
    ps = build(kind, 10 * job, count)
    noisy = build("real", 10 * job, count) if kind == "realnf" else None
    systems = ["ctl", "x3600", "x7200"] if kind == "realnf" else ["ctl", *WANDERS]
    c_params, c2 = c_parameters(_G["plan"]["gh_plan"])
    t0 = time.perf_counter()
    res = solve_systems(ps, ["c2-end-nofade"], c_params, c2)["c2-end-nofade"]
    t_c2 = time.perf_counter() - t0
    tasks, meta = [], []
    for i, x in enumerate(ps):
        a, b = x.first, x.first + x.rows
        t = x.own[a:b, 0].astype(np.float64) - float(x.own[a, 0])
        ox, oy = x.own[a:b, 1].astype(np.float64), x.own[a:b, 2].astype(np.float64)
        z, v = x.obs[a:b, 1].astype(np.float64), x.obs[a:b, 2] != 0
        pb = (t, ox, oy, z, v, sigma)
        cc = res[i]
        spc = np.array(
            [[t[max(p - 1, 0)], t[q]] for p, q in cc.transitions if q > p], dtype=np.float64
        ).reshape(-1, 2)
        tr = truth_rows(x)
        pick = np.arange(0, x.rows, every)
        meta.append(
            {
                "ordinal": int(x.ordinal),
                "rows": int(x.rows),
                "derived": len(x.meta.get("manoeuvres", [])),
                "true_range": np.hypot(tr[pick, 0] - tr[pick, 4], tr[pick, 1] - tr[pick, 5])
                .round(1)
                .tolist(),
            }
        )
        forced = None
        if noisy is not None:
            from tma2.timelate.corr import edited, estimate

            xn = noisy[i]
            pbn = (t, ox, oy, xn.obs[a:b, 1].astype(np.float64), xn.obs[a:b, 2] != 0, sigma)
            forced = tuple(float(u) for u in estimate(edited(pbn)[0]))
        for name in systems:
            tasks.append((name, pb, cc.states, spc, tr, pick, forced))
    workers = int(os.environ.get("CTLX_WORKERS", os.cpu_count() or 1))
    with get_context("spawn").Pool(workers, initializer=_setup) as pool:
        outs = pool.map(_task, tasks, chunksize=1)
    n_sys = len(systems)
    periods = []
    for i, m in enumerate(meta):
        m["systems"] = {o["system"]: o for o in outs[i * n_sys : (i + 1) * n_sys]}
        periods.append(m)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(
            {"kind": kind, "job": job, "seconds_c2": t_c2, "wanders": WANDERS, "periods": periods}
        )
    )
    print("done", kind, job, f"{time.perf_counter() - t0:.0f}s")


if __name__ == "__main__":
    main()
