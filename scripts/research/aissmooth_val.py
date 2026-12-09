"""Tune / read the AIS-fitted smoother on engagements around validation-day tracks (development).

Engagements by ``real.tengage.real`` (the AIS training branch's layout: ownship plans on the
bearing alone) around tracks of the sprint pool's validation days, with a spent engagement seed
(no seed claimed). For each engagement: ``ctl`` (from nothing; no C″ start), then the smoother
from ``ctl``'s track at each ``q_scale``; errors per scored row (every 6th) in relative range,
course (deg), speed (kt). One JSON per engagement, resumable.

Usage: aissmooth_val.py BANK.npz PARAMS.json OUTDIR START COUNT [--seed 382] [--scales 0.5,1,2]
Run from a checkout of the AIS training branch (for ``real.tengage``) with this module on path.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("bank")
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("start", type=int)
    ap.add_argument("count", type=int)
    ap.add_argument("--seed", type=int, default=382)
    ap.add_argument("--scales", default="0.25,1,4")
    a = ap.parse_args()

    import torch

    from tma2.real import tengage
    from tma2.timelate.aissmooth import Params, smooth
    from tma2.timelate.carry import solve_ctl
    from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
    from tma2.timelate.prior import ManoeuvrePrior
    from tma2.timelate.score import row_errors

    torch.set_default_dtype(torch.float64)
    torch.set_num_threads(1)
    plan = json.loads(Path("configs/timelate/tl-r-a.json").read_text())
    settings = plan["settings"]
    priors = {
        "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
        "broad": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior_broad"]).read_text()), 3),
    }
    eng = json.loads(Path("configs/regress/ais-engage.json").read_text())
    R = json.loads(Path("configs/timelate/tl-ranges.json").read_text())
    bank = np.load(a.bank)
    base = Params.load(a.params)
    scales = [float(u) for u in a.scales.split(",")]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tg, sp = bank["tgt"], bank["spans"]
    for k in range(a.start, min(a.start + a.count, tg.shape[0])):
        f = out / f"{k}.json"
        if f.exists():
            continue
        t0 = time.perf_counter()
        spans = sp[sp[:, 0] == k][:, 1:]
        e = tengage.real(tg[k], spans, k, a.seed, eng, R)
        n = int(e["samples"])
        t = np.arange(n) * 5.0
        ox, oy = e["own"][:n, 0].astype(np.float64), e["own"][:n, 1].astype(np.float64)
        z = e["bearing"][:n].astype(np.float64)
        v = e["valid"][:n].astype(bool)
        pb = (t, ox, oy, z, v, float(e["sigma"]))
        tgt = e["tgt"][:n]
        truth = np.column_stack([tgt[:, 0], tgt[:, 1], tgt[:, 2], tgt[:, 3], ox, oy])
        pick = np.arange(0, n, 6)
        nan = np.full((n, 4), np.nan)
        res = solve_ctl(pb, priors, nan, np.zeros((0, 2)), settings)
        rec: dict = {"index": k, "derived": int(spans.shape[0]), "rows": n}
        if res is None:
            rec["ctl"] = None
        else:
            st, ctl_spans = res
            rec["ctl"] = row_errors(st, truth)[pick, :3].round(6).tolist()
            rec["ctl_declared"] = int(np.asarray(ctl_spans).shape[0])
            pe, _ = edited(pb)
            sh, tau = estimate(pe)
            px = effective(pe, sh, tau) if sh >= MIN_SHARE else pe
            for s in scales:
                p = Params(**{**base.to_dict(), "q_scale": s})
                xs, note = smooth(px, st, p)
                rec[f"sm{s:g}"] = row_errors(xs, truth)[pick, :3].round(6).tolist()
                rec[f"sm{s:g}_note"] = note
        rec["seconds"] = time.perf_counter() - t0
        f.write_text(json.dumps(rec))
        print(k, f"{rec['seconds']:.0f}s", flush=True)


if __name__ == "__main__":
    main()
