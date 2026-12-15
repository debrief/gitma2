# ruff: noqa
"""Noise-free decomposition of ctl on spec 049 validation real periods (development, spent seed 382).

Kinds: real (normal bearings), realnf (same draws x sigma 0; stated sigma unchanged; ctl as is),
realnf-w (noise-free, ctl's correlation widening switched to the noisy run's choice),
twin (Annex B twin, normal bearings).
Usage: python nf_ctl.py KIND SHARD [SHARD...]   (shard k = ordinals 10k..10k+9, as the CI run)
Writes /tmp/nf/res/<kind>_<ordinal>.json (resumable).
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

from tma2.real.split import periods as real_periods
from tma2.timelate.carry import MARGIN, QUIET, _search, solve_ctl
from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
from tma2.timelate.hedge import declared, elimination_path, pool
from tma2.timelate.prior import ManoeuvrePrior
from tma2.timelate.score import row_errors, truth_rows
from tma2.timelate.systems import c_parameters, solve_systems

torch.set_default_dtype(torch.float64)
OUT = Path("/tmp/nf/res")
OUT.mkdir(parents=True, exist_ok=True)
plan = json.loads(Path("configs/timelate/tl-r-a.json").read_text())
settings = plan["settings"]
priors = {
    "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
    "broad": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior_broad"]).read_text()), 3),
}
c_params, c2 = c_parameters(plan["gh_plan"])
ecfg = json.loads(Path("configs/real/engage-val.json").read_text())
R = json.loads(Path(ecfg["target_ranges"]).read_text())
SIGMA = float(ecfg["noise_sigma_rad"])


def build(kind, start, count):
    cfg = dict(ecfg)
    pk = "twin" if kind == "twin" else "real"
    if kind.startswith("realnf"):
        cfg["noise_sigma_rad"] = 0.0  # same gaussian draws consumed, multiplied by 0
    ps = real_periods("validation", pk, start, count, cfg, R, 12)
    for p in ps:
        p.meta["parameters"]["noise_sigma_rad"] = SIGMA  # the solver's stated sigma unchanged
    return ps


def ctl_forced(pb, c_states, spc, use_corr, share_tau):
    """solve_ctl with the correlation widening decided from outside (the noisy run's)."""
    pe, n_edit = edited(pb)
    if use_corr:
        px = effective(pe, *share_tau)
        which = "ctl"
    else:
        px = pe
        which = "edit" if n_edit else "plain"
    top = int(settings["candidates"])
    s = {**settings, "candidates": top}
    sets = [
        [(h, f"{which}/{k}") for h, _p in _search(px, priors[k], c_states, spc, s, None)]
        for k in ("v3", "broad")
    ]
    cands = pool(sets, top)
    if not cands:
        return None
    h0, tag0 = cands[0]
    path = elimination_path(px, h0, priors[tag0.split("/")[1]])
    h = path[declared(path, MARGIN, QUIET)]
    return h.fit.states, h.fit.spans


def main():
    kind = sys.argv[1]
    every = int(settings["score_every"])
    for sh in [int(a) for a in sys.argv[2:]]:
        start = 10 * sh
        ps = build(kind, start, 10)
        noisy = {p.ordinal: p for p in build("real", start, 10)} if kind == "realnf-w" else {}
        todo = [p for p in ps if not (OUT / f"{kind}_{p.ordinal}.json").exists()]
        if not todo:
            continue
        t0 = time.perf_counter()
        import pickle

        cf = OUT.parent / f"c2_{kind}_{sh}.pkl"
        if cf.exists():
            res = pickle.loads(cf.read_bytes())
        else:
            res = solve_systems(ps, ["c2-end-nofade"], c_params, c2)  # whole shard, as CI chunks it
            cf.write_bytes(pickle.dumps(res))
        tc2 = time.perf_counter() - t0
        for i, x in enumerate(ps):
            f = OUT / f"{kind}_{x.ordinal}.json"
            if f.exists():
                continue
            a, b = x.first, x.first + x.rows
            t = x.own[a:b, 0].astype(np.float64) - float(x.own[a, 0])
            ox, oy = x.own[a:b, 1].astype(np.float64), x.own[a:b, 2].astype(np.float64)
            z, v = x.obs[a:b, 1].astype(np.float64), x.obs[a:b, 2] != 0
            pb = (t, ox, oy, z, v, SIGMA)
            cc = res["c2-end-nofade"][i]
            spc = np.array(
                [[t[max(p - 1, 0)], t[q]] for p, q in cc.transitions if q > p], dtype=np.float64
            ).reshape(-1, 2)
            pe, n_edit = edited(pb)
            share_e, tau_e = estimate(pe)
            t1 = time.perf_counter()
            if kind == "realnf-w":
                xn = noisy[x.ordinal]
                pbn = (t, ox, oy, xn.obs[a:b, 1].astype(np.float64), xn.obs[a:b, 2] != 0, SIGMA)
                sh_n, tau_n = estimate(edited(pbn)[0])
                share_e, tau_e = sh_n, tau_n  # recorded: the noisy run's estimate, used here
                out = ctl_forced(pb, cc.states, spc, sh_n >= MIN_SHARE, (sh_n, tau_n))
            else:
                out = solve_ctl(pb, priors, cc.states, spc, settings)
            took = time.perf_counter() - t1
            tr = truth_rows(x)
            pick = np.arange(0, x.rows, every)
            if out is None:
                err = np.full(pick.size, np.nan)
                spans = []
            else:
                err = row_errors(out[0], tr)[pick, 0]
                spans = np.asarray(out[1]).tolist()
            e2 = row_errors(cc.states, tr)[pick, 0]
            rec = {
                "ordinal": int(x.ordinal),
                "kind": kind,
                "rows": int(x.rows),
                "derived": len(x.meta["manoeuvres"]),
                "edited": n_edit,
                "share": share_e,
                "tau": tau_e,
                "use_corr": bool(share_e >= MIN_SHARE),
                "declared_spans": spans,
                "n_declared": len(spans),
                "c2_transitions": len(spc),
                "seconds_ctl": took,
                "seconds_c2_shard": tc2,
                "err_range": [None if not np.isfinite(e) else float(e) for e in err],
                "err_c2_range": [None if not np.isfinite(e) else float(e) for e in e2],
            }
            f.write_text(json.dumps(rec))
            print(
                kind,
                x.ordinal,
                f"{took:.0f}s",
                "med",
                float(np.nanmedian(err)),
                "nd",
                len(spans),
                "share",
                round(share_e, 2),
                flush=True,
            )


if __name__ == "__main__":
    main()
