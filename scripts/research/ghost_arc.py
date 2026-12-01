"""Do ghosts exist inside the arc model, and what does the prior charge for them?
(Research note 16, follow-on A1; development work on a spent seed.)

For each period and each range scale λ, three fits with the track's mean range over the period held
at λ times the truth's:

- ``free0``: the ghost's structure (the truth's manoeuvres and one at each ownship turn, every
  one free to change course and speed) fitted to the *noise-free* bearings under the flat
  prior. Its cost says whether the arc model can express the ghost at all.
- ``ghost``: the same structure fitted to the period's bearings under Annex B's prior.
- ``same``: the truth's own structure (times and kinds) fitted the same way: what holding the
  manoeuvre count fixed costs.

Each row gives the bearings' cost and the prior's parts; "post" is −cost/2 plus the prior.

    uv run python scripts/research/ghost_arc.py <pack> <start> <count> <out.json>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from ghost_common import ghost, merged, periods, range_errors, range_pinned

from tma2.timelate.arc import start_from_track
from tma2.timelate.prior import ManoeuvrePrior, log_prior
from tma2.timelate.retest import joint_fit

LAMBDAS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0)


def _row(pb, fit, kinds, prior, p) -> dict[str, float]:  # type: ignore[no-untyped-def]
    t, ox, oy = pb[0], pb[1], pb[2]
    r0 = float(np.hypot(fit.theta[0] - ox[0], fit.theta[1] - oy[0]))
    parts = log_prior(prior, fit.theta, fit.spans, kinds, float(t[-1]), r0)
    e = range_errors(fit.states, p)
    return {
        "cost": float(fit.cost),
        **{k: float(v) for k, v in parts.items()},
        "post": float(-0.5 * fit.cost + sum(parts.values())),
        "log_range_ratio_median": float(np.median(e)),
        "log_range_ratio_iqr": float(np.subtract(*np.percentile(e, [75, 25]))),
    }


def main() -> None:
    pack, start, count, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    ranges = json.loads(Path("configs/timelate/tl-ranges.json").read_text())
    annex = ManoeuvrePrior.from_ranges(ranges, 3)
    flat = ManoeuvrePrior.from_ranges(ranges, 3, "flat")
    recs = []
    for p in periods(pack, start, count):
        pb = p.pb
        t_end = float(p.t[-1])
        z0 = np.arctan2(p.tgt[:, 0] - p.own[:, 0], p.tgt[:, 1] - p.own[:, 1])
        pb0 = (p.t, p.own[:, 0], p.own[:, 1], z0, np.ones_like(p.valid), p.sigma)
        gs = merged(p.spans, p.own_turns, t_end)
        gk = np.ones((gs.shape[0], 2), dtype=bool)
        r_true = float(np.hypot(p.tgt[:, 0] - p.own[:, 0], p.tgt[:, 1] - p.own[:, 1]).mean())
        th = start_from_track(p.tgt, p.t, p.spans)
        best = joint_fit(pb, th, p.spans, free_changes=p.kinds, prior=annex)
        rec = {
            "ordinal": p.ordinal,
            "seconds": t_end,
            "true_manoeuvres": int(p.spans.shape[0]),
            "own_turns": int(p.own_turns.shape[0]),
            "ghost_manoeuvres": int(gs.shape[0]),
            "mean_range_m": r_true,
            "truth": _row(pb, best, p.kinds, annex, p),
            "by_lambda": {},
        }
        for lam in LAMBDAS:
            g = ghost(p.own, p.tgt, lam)
            row = {}
            with range_pinned(pb, lam * r_true):
                f0 = joint_fit(pb0, start_from_track(g, p.t, gs), gs, free_changes=gk, prior=flat)
                row["free0"] = {"cost": float(f0.cost)}
                fg = joint_fit(pb, start_from_track(g, p.t, gs), gs, free_changes=gk, prior=annex)
                row["ghost"] = _row(pb, fg, gk, annex, p)
                fs = joint_fit(
                    pb,
                    start_from_track(g, p.t, p.spans),
                    p.spans,
                    free_changes=p.kinds,
                    prior=annex,
                )
                row["same"] = _row(pb, fs, p.kinds, annex, p)
            rec["by_lambda"][f"{lam:g}"] = row
        recs.append(rec)
        print(p.ordinal, rec["true_manoeuvres"], rec["own_turns"], flush=True)
        Path(out).write_text(json.dumps(recs, indent=1))


if __name__ == "__main__":
    main()
