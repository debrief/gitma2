"""Spec 040: copy files from the newest results branch matching a pattern.

    uv run python scripts/research/sl_fetch.py 'results/sl-e1-dev-*' experiments/sl-runs <dest>
    uv run python scripts/research/sl_fetch.py 'results/headroom-sl-e3-dev-off-plan-*' \
        experiments/headroom-runs <dest> [--only segmentations predictions decomp.json]

The branch's folder under the given root is copied to <dest> (outside the repository for large
files). Prints the branch and its run id.
"""

from __future__ import annotations

import argparse
import io
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pattern")
    ap.add_argument("root")
    ap.add_argument("dest")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    ls = subprocess.run(
        ["git", "ls-remote", "origin", f"refs/heads/{a.pattern}"],
        check=True, capture_output=True, text=True, cwd=ROOT,
    ).stdout.splitlines()  # fmt: skip
    refs = sorted((ln.split()[1] for ln in ls), key=lambda r: int(r.rsplit("-", 1)[1]))
    if not refs:
        print(f"no branch matches {a.pattern}")
        return 1
    ref = refs[-1]
    subprocess.run(["git", "fetch", "-q", "origin", ref], check=True, cwd=ROOT)
    top = subprocess.run(
        ["git", "ls-tree", "--name-only", f"FETCH_HEAD:{a.root}"],
        check=True, capture_output=True, text=True, cwd=ROOT,
    ).stdout.split()  # fmt: skip
    assert len(top) == 1, top
    src = f"FETCH_HEAD:{a.root}/{top[0]}"
    tar = subprocess.run(
        ["git", "archive", "--format=tar", src, *(a.only or [])],
        check=True, capture_output=True, cwd=ROOT,
    ).stdout  # fmt: skip
    dest = Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dest, filter="data")
    print(ref.removeprefix("refs/heads/"), "->", dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
