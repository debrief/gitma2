"""Spec 040: bind the decision record's files by digest.

    uv run python scripts/research/sl_digests.py experiments/<decision> [--check]

Writes (or checks) bound.json: the SHA-256 of every file the quoted runs read.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = [
    "configs/sl/protocol.json",
    "configs/sl/runs/e1-test.json",
    "configs/sl/runs/e2-test.json",
    "configs/headroom/sl-e3-test.json",
    "configs/headroom/sl-e2held-test.json",
    "configs/gateh/gh-a.json",
    "configs/rmis/all-conditions.json",
    "configs/man2-ranges.json",
    "configs/regress/held-course-ranges.json",
    ".github/workflows/sl.yml",
    ".github/workflows/headroom.yml",
    "src/tma2/headroom/omit.py",
    "src/tma2/headroom/variants.py",
    "src/tma2/headroom/cut.py",
    "src/tma2/headroom/edit.py",
    "src/tma2/detect/scan.py",
    "src/tma2/cli/omit.py",
    "src/tma2/cli/scannull.py",
    "src/tma2/cli/hpredict.py",
    "src/tma2/regress/decomp.py",
    "scripts/research/sl_plan.py",
    "scripts/research/sl_costs.py",
    "scripts/research/sl_e1.py",
    "scripts/research/sl_e2.py",
    "scripts/research/sl_e2held.py",
    "scripts/research/sl_e3.py",
]


def main() -> int:
    rec = Path(sys.argv[1])
    got = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in FILES}
    dest = rec / "bound.json"
    if "--check" in sys.argv:
        want = json.loads(dest.read_text())["files"]
        bad = [f for f in FILES if want.get(f) != got[f]]
        print("changed:", bad if bad else "none")
        return 1 if bad else 0
    dest.write_text(json.dumps({"files": got}, indent=1) + "\n")
    print(dest, len(got), "files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
