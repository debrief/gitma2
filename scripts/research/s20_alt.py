"""Note 20, design A, step 2 (owner 2026-12-07, "Judge ctl's alternative histories"): store
``ctl``'s runner-up tracks so the judge can choose among smooth alternatives (free, CPU).

For each period of a plan's split: ``ctl-d1-q0.01`` exactly as ``timelate.carry.solve_ctl``
runs it (edited bearings, correlation, the pooled v3 and broad searches, the elimination path,
the declaration at margin 1 and quiet 0.01), and every history it saw on the way: the pooled
candidates (up to ``settings.candidates``) and the declared candidate's elimination path. Each
history's track at the scorer's rows (every ``score_every``), its evidence and manoeuvre count.

    python scripts/research/s20_alt.py --plan configs/timelate/tl-s20-dev.json --split real-val \
        --start 0 --count 4 --out shard.npz
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.set_default_dtype(torch.float64)
    from tma2.real.split import periods as real_periods
    from tma2.timelate.carry import _search
    from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
    from tma2.timelate.hedge import declared, elimination_path, pool
    from tma2.timelate.prior import ManoeuvrePrior
    from tma2.timelate.score import truth_rows
    from tma2.timelate.systems import c_parameters, solve_systems

    plan = json.loads(Path(a.plan).read_text())
    st = plan["settings"]
    rc = plan["splits"][a.split]["real"]
    ecfg = json.loads(Path(rc["engage"]).read_text())
    rr = json.loads(Path(ecfg["target_ranges"]).read_text())
    periods = real_periods(rc["split"], rc["kind"], a.start, a.count, ecfg, rr,
                           int(rc.get("stride", 1)), str(rc.get("source", "049")),
                           rc.get("bank"), rc.get("twin_ranges"))  # fmt: skip
    priors = {
        "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
        "broad": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior_broad"]).read_text()), 3),
    }
    c_params, c2 = c_parameters(plan["gh_plan"])
    res = solve_systems(periods, ["c2-end-nofade"], c_params, c2)
    every = int(st["score_every"])
    top = int(st["candidates"])
    out: dict[str, list] = {k: [] for k in ("period", "cand", "evidence", "count", "declared",
                                             "on_path", "truth", "track")}  # fmt: skip
    for i, x in enumerate(periods):
        a0, b0 = x.first, x.first + x.rows
        t = x.own[a0:b0, 0].astype(np.float64) - float(x.own[a0, 0])
        ox, oy = x.own[a0:b0, 1].astype(np.float64), x.own[a0:b0, 2].astype(np.float64)
        z, v = x.obs[a0:b0, 1].astype(np.float64), x.obs[a0:b0, 2] != 0
        pb = (t, ox, oy, z, v, float(x.meta["parameters"]["noise_sigma_rad"]))
        cc = res["c2-end-nofade"][i]
        spc = np.array([[t[max(p - 1, 0)], t[q]] for p, q in cc.transitions if q > p],
                       dtype=np.float64).reshape(-1, 2)  # fmt: skip
        pe, _n = edited(pb)
        share, tau = estimate(pe)
        px = effective(pe, share, tau) if share >= MIN_SHARE else pe
        sets = [[(h, f"x/{k}") for h, _p in _search(px, priors[k], cc.states, spc, st, None)]
                for k in ("v3", "broad")]  # fmt: skip
        cands = pool(sets, top)
        if not cands:
            continue
        h0, tag0 = cands[0]
        path = elimination_path(px, h0, priors[tag0.split("/")[1]])
        j = declared(path, 1.0, 0.01)
        hs = [(h, 0) for h, _ in cands] + [(h, 1) for h in path]
        tr = truth_rows(x)
        pick = np.arange(0, x.rows, every)
        for k, (h, on_path) in enumerate(hs):
            out["period"].append(x.ordinal)
            out["cand"].append(k)
            out["evidence"].append(float(h.evidence))
            out["count"].append(int(h.fit.spans.shape[0]))
            out["declared"].append(bool(on_path and h is path[j]))
            out["on_path"].append(on_path)
            out["track"].append(h.fit.states[pick].astype(np.float32))
            out["truth"].append(tr[pick].astype(np.float32))
        print(f"period {x.ordinal}: {len(hs)} histories, declared {j} of path {len(path)}",
              flush=True)  # fmt: skip
    n = np.array([len(tk) for tk in out["track"]])
    T = int(n.max()) if len(n) else 0
    pad = lambda arrs: np.stack([np.pad(r, ((0, T - len(r)), (0, 0)), constant_values=np.nan)  # noqa: E731
                                 for r in arrs])  # fmt: skip
    np.savez(a.out, period=np.array(out["period"]), cand=np.array(out["cand"]),
             evidence=np.array(out["evidence"]), count=np.array(out["count"]),
             declared=np.array(out["declared"]), on_path=np.array(out["on_path"]),
             rows=n, track=pad(out["track"]) if T else np.zeros((0, 0, 4)),
             truth=pad(out["truth"]) if T else np.zeros((0, 0, 6)))  # fmt: skip


if __name__ == "__main__":
    main()
