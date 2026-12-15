"""Note 20, design A: a bank of (ownship, target) track pairs for the range-function judge.

Each entry is one time-late period on a 30-s grid (the scorer's every sixth 5-s row), at most
``T`` points: ownship and target velocities (float16, m/s, step to step) and the target's offset
from the ownship at the first point (float32). Positions are rebuilt by summing velocities.
Sources:

- ``gen``: the generator's engagements cut into periods as Gate T cuts them
  (Annex B, shifted, quiet ...), seeded from the bank's stream seed;
- ``real`` / ``wander`` / ``twin``: real AIS target tracks of a split of
  the sprint's pool with the long simulator's ownship (spec 049's ``real.engage``), the
  calibrated wander twin (spec 052) or the Annex B twin.

No bearings are stored: the judge never sees them (every candidate it scores lies on the same
bearing lines).

    python -m tma2.s20.bank --seed 398 --out part.npz --spec '[{"kind": "gen", "ranges":
        "configs/timelate/tl-ranges.json", "count": 2000}]'
    python -m tma2.s20.bank --out bank.npz --merge part1.npz part2.npz
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

STEP = 6  # 5-s rows per point
T = 241  # points in two hours
SOURCES = ("gen", "real", "wander", "twin")


def _pair(own: np.ndarray, tgt: np.ndarray, first: int, rows: int) -> tuple[Any, Any, Any, int]:
    """(own_v [T-1, 2], tgt_v [T-1, 2], offset [2], points) from 5-s arrays (t, x, y, ...)."""
    sl = slice(first, first + rows, STEP)
    o = own[sl, 1:3].astype(np.float64)[:T]
    g = tgt[sl, 1:3].astype(np.float64)[:T]
    n = len(o)
    ov = np.zeros((T - 1, 2), np.float16)
    tv = np.zeros((T - 1, 2), np.float16)
    ov[: n - 1] = np.diff(o, axis=0) / (STEP * 5.0)
    tv[: n - 1] = np.diff(g, axis=0) / (STEP * 5.0)
    return ov, tv, (g[0] - o[0]).astype(np.float32), n


def gen_periods(seed: int, ranges: str, start: int, count: int, work: Path) -> list[Any]:
    from tma2.timelate.periods import iter_periods

    out = work / f"{Path(ranges).stem}-{seed}"
    if not (out / "train.f32pack").exists():
        cmd = [sys.executable, "-m", "tma2.cli.generate", "--seed", str(seed), "--count",
               str(int((start + count) * 2.2) + 10), "--ranges", ranges, "--format", "f32pack",
               "--out", str(out), "--allow-dirty"]  # fmt: skip
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    return list(iter_periods(str(out / "train.f32pack"), start, count))


def real_periods(kind: str, split: str, source: str, start: int, count: int,
                 engage_cfg: dict[str, Any], stride: int = 1) -> list[Any]:  # fmt: skip
    from tma2.real.split import periods

    R = json.loads(Path(engage_cfg["target_ranges"]).read_text())
    kw: dict[str, Any] = {}
    if kind == "wander":
        kw = {"bank": "real/wander/bank-v3.npy", "twin_ranges": "configs/real/real-ranges.json"}
    return periods(split, kind, start, count, engage_cfg, R, stride=stride, source=source, **kw)


def build(seed: int, specs: list[dict[str, Any]], work: Path) -> dict[str, Any]:
    """``specs``: [{"kind": "gen", "ranges": ..., "start": 0, "count": N, "stream": k}, or
    {"kind": "real"|"wander"|"twin", "split": ..., "source": "sprint", "start": 0, "count": N,
    "engage": <engage json>, "stream": k}]. Each spec's draws come from
    ``derive_seed(seed, stream)``: the engagements for ``gen``, the ownships for the others."""
    from tma2.sim.prng import derive_seed

    ov: list[Any] = []
    tv: list[Any] = []
    off: list[Any] = []
    n: list[int] = []
    src: list[int] = []
    names: list[str] = []
    for k, spec in enumerate(specs):
        sub = int(derive_seed(np.uint64(seed), int(spec.get("stream", k)))) % (2**53)
        if spec["kind"] == "gen":
            ps = gen_periods(
                sub, spec["ranges"], int(spec.get("start", 0)), int(spec["count"]), work
            )
        elif spec["kind"] in ("real", "wander", "twin"):
            cfg = json.loads(Path(spec["engage"]).read_text())
            cfg["seed"] = sub
            ps = real_periods(spec["kind"], spec["split"], spec.get("source", "sprint"),
                              int(spec.get("start", 0)), int(spec["count"]), cfg,
                              int(spec.get("stride", 1)))  # fmt: skip
        else:
            raise SystemExit(f"kind {spec['kind']!r}: one of {SOURCES}")
        before = len(src)
        for p in ps:
            a, b, c, m = _pair(p.own, p.tgt, p.first, p.rows)
            if m < 40:  # under 20 minutes
                continue
            ov.append(a)
            tv.append(b)
            off.append(c)
            n.append(m)
            src.append(k)
        names.append(json.dumps(spec, sort_keys=True))
        print(f"{spec}: {len(src) - before} periods", flush=True)
    return {
        "own_v": np.stack(ov) if ov else np.zeros((0, T - 1, 2), np.float16),
        "tgt_v": np.stack(tv) if tv else np.zeros((0, T - 1, 2), np.float16),
        "offset": np.stack(off) if off else np.zeros((0, 2), np.float32),
        "points": np.array(n, np.int16),
        "source": np.array(src, np.int8),
        "source_names": np.array(names),
        "seed": np.array(seed),
    }


def merge(paths: list[str], out: str) -> None:
    """Concatenate banks; sources are renumbered by their spec text."""
    parts = [dict(np.load(p)) for p in paths]
    names: list[str] = []
    for b in parts:
        for s in b["source_names"].tolist():
            if s not in names:
                names.append(s)
    src = []
    for b in parts:
        local = b["source_names"].tolist()
        src.append(np.array([names.index(local[i]) for i in b["source"]], np.int8))
    res = {k: np.concatenate([b[k] for b in parts]) for k in ("own_v", "tgt_v", "offset", "points")}
    res["source"] = np.concatenate(src)
    res["source_names"] = np.array(names)
    res["seed"] = parts[0]["seed"]
    np.savez(out, **res)  # type: ignore[arg-type]
    print(f"{out}: {len(res['points'])} periods from {len(paths)} parts")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="tma2.s20.bank", description=__doc__)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--spec", help="a JSON list of source specs (see build)")
    ap.add_argument("--merge", nargs="*")
    ap.add_argument("--out", required=True)
    ap.add_argument("--work")
    a = ap.parse_args(argv)
    if a.merge:
        merge(a.merge, a.out)
        return
    with tempfile.TemporaryDirectory() as tmp:
        b = build(a.seed, json.loads(a.spec), Path(a.work or tmp))
    np.savez(a.out, **b)
    print(f"{a.out}: {len(b['points'])} periods")


if __name__ == "__main__":
    main()
