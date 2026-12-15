"""Offline re-declaration of ``ctl`` on stored elimination paths (overnight 2026-12-09; development).

A spec 049 run stores, per period, ``ctl``'s elimination path (each step's spans, kinds and
evidence). Each step is refitted here (``search._score`` under the step's prior, on ``ctl``'s
own problem: wild bearings edited, effective sd where its correlation estimate says so), its
track scored against the truth, and the declaration read at any margin and quiet probability.

Usage (tl12-evidence.yml convention): redeclare.py SPLIT JOB OUT.json
  SPLIT real-val|twin-val|real-test|twin-test; JOB = shard of 10 ordinals (by position in the
  stored periods file). Stored run directory from env REDECLARE_RUN (a results branch path).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ENGAGE = {
    "val": ("configs/real/engage-val.json", "validation", 12),
    "test": ("configs/real/engage-test.json", "test", 9),
}
MARGINS = (0.0, 1.0, 2.0, 3.0, 5.0, 8.0)
QUIETS = (0.0, 0.01, 0.1, 0.5)


def main() -> None:
    import torch

    from tma2.real.split import periods as real_periods
    from tma2.timelate.arc import fit_arc, start_from_track
    from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
    from tma2.timelate.hedge import with_quiet
    from tma2.timelate.prior import ManoeuvrePrior
    from tma2.timelate.run import nominal_starts
    from tma2.timelate.score import row_errors, truth_rows
    from tma2.timelate.search import _score

    torch.set_default_dtype(torch.float64)
    split, job, dest = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
    kind, part = split.split("-")
    run = Path(os.environ["REDECLARE_RUN"])
    plan = json.loads((run / "plan.json").read_text())
    settings = plan["settings"]
    priors = {
        "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
        "broad": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior_broad"]).read_text()), 3),
    }
    stored = json.loads((run / f"{split}.periods.json").read_text())[10 * job : 10 * job + 10]
    eng, which, stride = ENGAGE[part]
    ecfg = json.loads(Path(eng).read_text())
    rr = json.loads(Path(ecfg["target_ranges"]).read_text())
    sigma = float(ecfg["noise_sigma_rad"])
    every = int(settings["score_every"])
    out = []
    for sp in stored:
        o = int(sp["ordinal"])
        t0 = time.perf_counter()
        ps = [
            y
            for y in real_periods(which, kind, max(0, o - 3), 6, ecfg, rr, stride)
            if int(y.ordinal) == o
        ]
        if not ps:
            print(o, "not rebuilt", flush=True)
            continue
        x = ps[0]
        assert int(x.ordinal) == o, (x.ordinal, o)
        a, b = x.first, x.first + x.rows
        t = x.own[a:b, 0].astype(np.float64) - float(x.own[a, 0])
        ox, oy = x.own[a:b, 1].astype(np.float64), x.own[a:b, 2].astype(np.float64)
        z, v = x.obs[a:b, 1].astype(np.float64), x.obs[a:b, 2] != 0
        pb = (t, ox, oy, z, v, sigma)
        pe, _n = edited(pb)
        share, tau = estimate(pe)
        px = effective(pe, share, tau) if share >= MIN_SHARE else pe
        h = sp["histories"]["ctl"]
        prior = priors[h["prior"].split("/")[1]]
        tr = truth_rows(x)
        pick = np.arange(0, x.rows, every)
        path = h["path"]
        specs = [
            (
                np.array(st["spans"], dtype=np.float64).reshape(-1, 2),
                np.array(st["kinds"], dtype=bool).reshape(-1, 2),
            )
            for st in path
        ]

        def refit(spans, kinds, starts, t=t, ox=ox, oy=oy, px=px, prior=prior):
            got = []
            for th0 in starts:
                f = fit_arc(t, ox, oy, px[3], px[4], float(px[5]), spans, th0, free=kinds)
                got.append(_score(px, f.theta, spans, kinds, prior))
            return got

        fits: list = [None] * len(path)
        for sweep in range(2):  # nominal starts, then starts from the other steps' tracks
            for i, (spans, kinds) in enumerate(specs):
                if sweep == 0:
                    starts = [
                        np.concatenate([q0, np.zeros(2 * spans.shape[0])])
                        for q0 in nominal_starts(px)
                    ]
                else:
                    starts = [
                        start_from_track(fits[j].fit.states, t, spans)
                        for j in range(len(path))
                        if j != i
                    ]
                for hh in refit(spans, kinds, starts):
                    d = abs(hh.evidence - path[i]["evidence"])
                    if fits[i] is None or d < abs(fits[i].evidence - path[i]["evidence"]):
                        fits[i] = hh
        steps = []
        for i, st in enumerate(path):
            hh = fits[i]
            e = row_errors(hh.fit.states, tr)[pick, :3]
            steps.append(
                {
                    "m": int(specs[i][0].shape[0]),
                    "evidence_stored": float(st["evidence"]),
                    "evidence": float(hh.evidence),
                    "legs": float(hh.parts.get("legs", np.nan)),
                    "quiet": {f"{q:g}": float(with_quiet(hh, q)) for q in QUIETS},
                    "err_med": [float(np.nanmedian(e[:, j])) for j in range(3)],
                }
            )
        out.append(
            {
                "ordinal": o,
                "derived": len(x.meta.get("manoeuvres", [])),
                "declared_stored": h["declared"],
                "steps": steps,
                "seconds": time.perf_counter() - t0,
            }
        )
        print(
            o,
            len(steps),
            f"{time.perf_counter() - t0:.0f}s",
            [round(s["evidence"] - s["evidence_stored"], 1) for s in steps],
            flush=True,
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(
            {"split": split, "job": job, "periods": out, "margins": MARGINS, "quiets": QUIETS}
        )
    )


if __name__ == "__main__":
    main()
