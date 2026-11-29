"""Spec 042: bind the decision record's files by digest (as spec 041's hc_digests.py).

uv run python scripts/research/gc_digests.py experiments/<decision> [--check]
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = [
    "configs/gc/protocol.json",
    "configs/gc/conditions.json",
    "configs/sl/runs/gc-test-held.json",
    "configs/sl/runs/gc-test-man-a.json",
    "configs/sl/runs/gc-test-man-b.json",
    "configs/headroom/gc-test-man.json",
    "configs/headroom/gc-test-held.json",
    "configs/gateh/gh-a.json",
    "configs/man2-ranges.json",
    "configs/regress/held-course-ranges.json",
    ".github/workflows/sl.yml",
    ".github/workflows/headroom.yml",
    "src/tma2/headroom/follow.py",
    "src/tma2/headroom/hard.py",
    "src/tma2/headroom/cut.py",
    "src/tma2/detect/scan.py",
    "src/tma2/timelate/corr.py",
    "src/tma2/timelate/thin.py",
    "src/tma2/cli/hcut.py",
    "src/tma2/cli/hpredict.py",
    "src/tma2/regress/decomp.py",
    "scripts/research/hc_eval.py",
    "scripts/research/gc_eval.py",
    "scripts/research/gc_rules.py",
    "scripts/research/gc_match.py",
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
