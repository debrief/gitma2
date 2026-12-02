"""The null-calibrated declaration on periods with no stored record (research note 16,
follow-on B; development work on a spent seed).

Runs the standing control's own pipeline on each period (wild bearings edited, an effective
sd where the errors look correlated, the search under Annex B's prior and the broadened one
started from nothing, the pooled best history's elimination path) and reads the path with
``nullscan_dev``'s rules. No history is refitted and nothing of the truth is used. The
control's start from C″ is left out (C″ needs the physics layer; the records say the search
is as good started from nothing).

    uv run python scripts/research/nullscan_fresh.py <pack> <start> <count> <out.json>
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from ghost_audit import _match
from ghost_common import periods, range_errors
from nullscan_dev import ALPHAS, _declared, _with_quiet, null_quantiles, scan_bases, statistic

from tma2.timelate.carry import _search
from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
from tma2.timelate.hedge import elimination_path, pool
from tma2.timelate.prior import ManoeuvrePrior

SETTINGS = {"steps": 12, "max_manoeuvres": 10, "candidates": 10}


def main() -> None:
    pack, start, count, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    priors = {
        "v3": ManoeuvrePrior.from_ranges(
            json.loads(Path("configs/timelate/tl-ranges.json").read_text()), 3
        ),
        "broad": ManoeuvrePrior.from_ranges(
            json.loads(Path("configs/timelate/tl-broad.json").read_text()), 3
        ),
    }
    done = json.loads(Path(out).read_text()) if Path(out).exists() else []
    seen = {d["ordinal"] for d in done}
    for p in periods(pack, start, count):
        if p.ordinal in seen:
            continue
        t0 = time.perf_counter()
        rng = np.random.default_rng([341, p.ordinal])
        pe, n_edit = edited(p.pb)
        share, tau = estimate(pe)
        use = share >= MIN_SHARE
        px = effective(pe, share, tau) if use else pe
        dt = float(np.median(np.diff(p.t)))
        rho = math.exp(-dt / tau) if use and tau > 0 else 0.0
        nan = np.full((p.t.shape[0], 4), np.nan)
        sets = [
            [(h, key) for h, _ in _search(px, priors[key], nan, np.zeros((0, 2)), SETTINGS, None)]
            for key in ("v3", "broad")
        ]
        cands = pool(sets, SETTINGS["candidates"])
        if not cands:
            continue
        h0, key = cands[0]
        rows = []
        for h in elimination_path(px, h0, priors[key]):
            r, q, u = scan_bases(px, h.fit)
            m = int(h.fit.spans.shape[0])
            invented, missed = _match(h.fit.spans, p.spans)
            rows.append(
                {
                    "manoeuvres": m,
                    "evidence": float(h.evidence),
                    "evidence_quiet": _with_quiet(float(h.evidence), float(h.parts["legs"]), m),
                    "cost": float(h.fit.cost),
                    "statistic": statistic(r, u, r.size - q.shape[1]),
                    "null": [
                        float(x)
                        for x in null_quantiles(
                            q, u, px[4].astype(bool), share if use else 0.0, rho, rng
                        )
                    ],
                    "candidates": int(u.shape[1] // 2),
                    "abs_log_range": float(np.median(np.abs(range_errors(h.fit.states, p)))),
                    "invented": len(invented),
                    "missed": len(missed),
                    "rms": float(math.sqrt(h.fit.cost / max(r.size - q.shape[1], 1))),
                }
            )
        ev = [r["evidence_quiet"] for r in rows]
        decl = {"ctl-d1": _declared(ev, 1.0), "ctl-d5": _declared(ev, 5.0), "top": 0}
        for j, a in enumerate(ALPHAS):
            i = len(rows) - 1
            while i > 0 and rows[i]["statistic"] > rows[i]["null"][j]:
                i -= 1
            decl[f"null-{a:g}"] = i
        done.append(
            {
                "ordinal": p.ordinal,
                "seconds": float(p.t[-1]),
                "true": int(p.spans.shape[0]),
                "own_turns": int(p.own_turns.shape[0]),
                "edited": n_edit,
                "share": share,
                "path": rows,
                "declared": decl,
                "took_s": time.perf_counter() - t0,
            }
        )
        Path(out).write_text(json.dumps(done))
        print(len(done), round(done[-1]["took_s"], 1), flush=True)


if __name__ == "__main__":
    main()
