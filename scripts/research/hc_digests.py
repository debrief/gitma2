"""Spec 041: bind the decision record's files by digest (as spec 040's sl_digests.py).

uv run python scripts/research/hc_digests.py experiments/<decision> [--check]
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = [
    "configs/hc/protocol.json",
    "configs/headroom/hc-test-man.json",
    "configs/headroom/hc-test-held.json",
    "configs/sl/runs/hc-test-omit.json",
    "configs/sl/runs/hc-test-scan.json",
    "configs/gateh/gh-a.json",
    "configs/rmis/all-conditions.json",
    "configs/man2-ranges.json",
    "configs/regress/held-course-ranges.json",
    ".github/workflows/sl.yml",
    ".github/workflows/headroom.yml",
    "src/tma2/headroom/hard.py",
    "src/tma2/headroom/cut.py",
    "src/tma2/headroom/omit.py",
    "src/tma2/detect/scan.py",
    "src/tma2/cli/hpredict.py",
    "src/tma2/regress/decomp.py",
    "scripts/research/hc_held.py",
    "scripts/research/hc_match.py",
    "scripts/research/hc_rules.py",
    "scripts/research/sl_e1.py",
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
