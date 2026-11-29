"""Spec 040: the costs files of E3's detectable-only variants, from tma2-omit's records.

    uv run python scripts/research/sl_costs.py <dir of omit-*.json> <stage>

For each condition of the stage's ``detectable`` block in configs/sl/protocol.json, writes
``configs/sl/costs-<stage>-<condition>.json``: {ordinal: {scored row: [cost ÷ threshold per
change]}} in the block's unit, negative costs floored at zero. A change not begun by the row
carries a large value: the solve is not told it either way. The variant keeps changes at or
above 1.
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOT_BEGUN = 1e30


def main() -> int:
    src, stage = sys.argv[1], sys.argv[2]
    det = json.loads((ROOT / "configs/sl/protocol.json").read_text())["detectable"][stage]
    for cond, thr in det["thresholds"].items():
        out: dict[str, dict[str, list[float]]] = {}
        for path in sorted(glob.glob(f"{src}/omit-{cond}-*.json")):
            for e in json.loads(Path(path).read_text())["engagements"]:
                out[str(e["ordinal"])] = {
                    str(k): [
                        NOT_BEGUN if c is None else round(max(float(c), 0.0) / float(thr), 4)
                        for c in e["costs"][str(k)][det["unit"]]
                    ]
                    for k in e["cutoffs"]["scored"]
                }
        dest = ROOT / f"configs/sl/costs-{stage}-{cond}.json"
        dest.write_text(json.dumps(out, sort_keys=True, separators=(",", ":")) + "\n")
        print(dest, len(out), "engagements, threshold", thr, det["unit"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
