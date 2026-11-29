"""Spec 040 supplement (post hoc): keep-or-drop files for two oracle controls.

    uv run python scripts/research/sl_oracle_costs.py <omit dir> <dir with <cond>/segmentations> <stage>

Through the detectable-only variant's mechanism (a value under 1 drops a change), writes for
each condition ``configs/sl/drop-<stage>-detmiss-<cond>.json`` (the told-truth structure without
the detectable changes C″ had missed at that scored row) and ``drop-<stage>-allmiss-<cond>.json``
(without every change C″ had missed). Found: a declared transition overlapping
[start − 120 s, end + 120 s]. Detectable: the protocol's threshold for the stage.
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sl_e1 import _found, _segments  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
KEEP = 1e30


def main() -> int:
    src, runs, stage = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
    det = json.loads((ROOT / "configs/sl/protocol.json").read_text())["detectable"][stage]
    for cond, thr in det["thresholds"].items():
        segs = _segments(runs / cond / "segmentations" / "c2.ndjson.gz")
        a: dict[str, dict[str, list[float]]] = {}
        b: dict[str, dict[str, list[float]]] = {}
        dropped = [0, 0]
        for path in sorted(glob.glob(f"{src}/omit-{cond}-*.json")):
            for e in json.loads(Path(path).read_text())["engagements"]:
                o = str(e["ordinal"])
                a[o], b[o] = {}, {}
                for k in e["cutoffs"]["scored"]:
                    spans = segs.get((e["ordinal"], k), [])
                    va, vb = [], []
                    for m, c in zip(e["manoeuvres"], e["costs"][str(k)][det["unit"]], strict=True):
                        missed = c is not None and not _found(m, spans, 120.0)
                        isdet = c is not None and max(float(c), 0.0) >= float(thr)
                        va.append(0.0 if missed and isdet else KEEP)
                        vb.append(0.0 if missed else KEEP)
                        dropped[0] += missed and isdet
                        dropped[1] += missed
                    a[o][str(k)], b[o][str(k)] = va, vb
        for name, doc in (("detmiss", a), ("allmiss", b)):
            dest = ROOT / f"configs/sl/drop-{stage}-{name}-{cond}.json"
            dest.write_text(json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n")
        print(cond, "change-rows dropped: detectable misses", dropped[0], "all misses", dropped[1])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
