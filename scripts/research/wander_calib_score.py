"""Spec 052 calibration, the registered reading (decision record
``experiments/20261206-wander-calib-decision/``): T1 to T4, each system's real ÷ calibrated twin
(per period, day bootstrap, spec 049's ``full_reading``), and the registered logic.

A system's twin stands in if its range interval lies inside [1/1.5, 1.5] (spec 052's W3 band,
spec 049's R1 line). The calibrated twin stands in for real targets if it does for all four;
for ``ctl`` alone (T1) if T1 passes.

    PYTHONPATH=src python scripts/research/wander_calib_score.py <run dir> --suffix val|test \
        --out <json>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wander_dev_read as w  # noqa: E402

from tma2.real.split import MAX_DERIVED  # noqa: E402
from tma2.real.study import _Z, days_of, full_reading, period_medians  # noqa: E402

PLAN = Path("configs/timelate/tl-wcal-a.json")
BAND = (1 / 1.5, 1.5)
SYSTEMS = {"T1": "ctl-d1-q0.01", "T2": "c2", "T3": "imm", "T4": "ekf"}


def inside(r: dict[str, Any]) -> bool:
    lo, hi = r["interval"]
    return bool(BAND[0] < lo and hi < BAND[1])


def decide(reads: dict[str, dict[str, Any]]) -> dict[str, Any]:
    each = {t: inside(reads[t]["range"]) for t in SYSTEMS}
    if all(each.values()):
        out = "the calibrated twin stands in for real targets for all four systems"
    elif each["T1"]:
        out = "the calibrated twin stands in for real targets for ctl, not shown for all four"
    else:
        out = "the calibrated twin is not shown to stand in for real targets"
    return {"each": each, "outcome": out}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("--suffix", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    plan = json.loads(PLAN.read_text())
    data = {k: w.load(a.run, k, a.suffix) for k in ("real", "cal")}
    rt = {r["ordinal"]: len(r["true"]) for r in data["real"][1]}
    have = [{r["ordinal"] for r in data[k][1]} for k in data]
    both = set.intersection(*have)
    over = {o for o in both if rt[o] > MAX_DERIVED}
    keep = both - over
    for k in data:
        w.keep(*data[k], keep)
    ir, R, bound = period_medians(_Z(data["real"][0]))
    ic, C, _ = period_medians(_Z(data["cal"][0]))
    if not np.array_equal(ir, ic):
        raise ValueError("real and calibrated-twin periods differ")
    blk = plan["splits"][f"real-{a.suffix}"]["real"]
    days = days_of(blk["split"], int(ir.max()) + 1, int(blk["stride"]), source=str(blk["source"]))[
        ir
    ]
    reads = {t: full_reading(R[s], C[s], days, bound) for t, s in SYSTEMS.items()}
    out: dict[str, Any] = {
        "periods": int(ir.size),
        "days": int(np.unique(days).size),
        "left_out_over_max_derived": sorted(int(o) for o in over),
        "unpaired": sorted(int(o) for o in set.union(*have) - both),
        "band": list(BAND),
        "systems": SYSTEMS,
        **reads,
        "decision": decide(reads),
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1) + "\n")
    for t, s in SYSTEMS.items():
        r = reads[t]["range"]
        print(t, s, round(r["geometric_mean"], 3), [round(x, 3) for x in r["interval"]])
    print(out["decision"])


if __name__ == "__main__":
    main()
