"""Spec 052 US2: real periods, their Annex B twins and their wander twins, side by side.

For each period of a real split (spent seeds only here), the target tracks of the three
kinds are passed through spec 049's derived-manoeuvre rule. The script reports:

- the number of derived manoeuvres per period;
- the course range over 60 and 120 minutes, within quiet stretches (between derived
  manoeuvres, as in ``wander_char``) and on periods with none.

No estimator runs and nothing is scored.

    PYTHONPATH=src python scripts/research/wander_twin_check.py --split validation \
        --engage configs/real/engage-val.json --stride 12 --out experiments/<dir>/twin-check.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wander_char as wc  # noqa: E402

from tma2.real import engage, segment, split  # noqa: E402
from tma2.real.wander import wander_twin  # noqa: E402

QS = (0.1, 0.25, 0.5, 0.75, 0.9)


def rec_of(tgt: np.ndarray) -> dict[str, Any]:
    der = segment.derive(tgt)
    return {
        "tgt": tgt[::6].astype(np.float64),
        "spans": [(m["start_index"] // 6, m["end_index"] // 6) for m in der],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="validation")
    ap.add_argument("--engage", default="configs/real/engage-val.json")
    ap.add_argument("--stride", type=int, default=12)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = json.loads(Path(a.engage).read_text())
    R = json.loads(Path(cfg["target_ranges"]).read_text())
    kinds: dict[str, list[dict[str, Any]]] = {"real": [], "twin": [], "wander": []}
    for ordinal, tp in split.track_periods(a.split, 0, a.count, stride=a.stride):
        real, twin = engage.engage(tp, ordinal, int(cfg["seed"]), cfg, R)
        if len(real.meta["manoeuvres"]) > split.MAX_DERIVED:
            continue
        w = wander_twin(tp, ordinal, int(cfg["seed"]), cfg, R)
        for k, e in (("real", real), ("twin", twin), ("wander", w)):
            kinds[k].append(rec_of(e.tgt))
    out: dict[str, Any] = {"split": a.split, "stride": a.stride, "quantiles": list(QS)}
    for k, recs in kinds.items():
        quiet = [r for r in recs if not r["spans"]]
        sts = [x for r in recs for x in wc.stretches(r)]
        out[k] = {
            "periods": len(recs),
            "quiet_periods": len(quiet),
            "derived_per_period_mean": float(np.mean([len(r["spans"]) for r in recs])),
            "derived_per_period_median": float(np.median([len(r["spans"]) for r in recs])),
            "stretch_range60": [wc.q(wc.stretch_window_ranges(sts, 60), u) for u in QS],
            "quiet_range120": [wc.q(wc.window_ranges(quiet, 120), u) for u in QS],
        }
        wc.MIN_STRETCH_S = 900.0  # twins' legs are short: 15-minute windows in 15-minute stretches
        sts15 = [x for r in recs for x in wc.stretches(r)]
        out[k]["stretch_range15"] = [wc.q(wc.stretch_window_ranges(sts15, 15), u) for u in QS]
        out[k]["stretches15_hours"] = float(sum(x[-1, 0] - x[0, 0] for x in sts15) / 3600)
        wc.MIN_STRETCH_S = 1200.0
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
