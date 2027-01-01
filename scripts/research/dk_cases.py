"""Danish tracks check (2027-01-01): the plan's strides, and what kind of periods a split holds.

    PYTHONPATH=src:scripts/research python scripts/research/dk_cases.py resolve <plan> <out plan>
    PYTHONPATH=src:scripts/research python scripts/research/dk_cases.py info <plan> <split> \\
        <start> <n> <out.json>

``resolve``: a split whose ``real`` block names ``target`` and no ``stride`` gets the stride that
spreads about that many periods over every day of its pool (total // target, at least 1), and
its count of periods; nothing but the pool's size enters. ``info``: per period, the vessel's
class, the count of derived manoeuvres, the target's median speed, how far its course moved in
all, and the range at the start and on average. Nothing that names a vessel.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import split_fresh as sf

from tma2.real import track
from tma2.real.split import days


def total(split: str, source: str) -> int:
    return sum(len(track.starts(r)) for f in days(split, source=source) for r in track.read_day(f))


def resolve(plan_file: str, out: str) -> None:
    plan = json.loads(Path(plan_file).read_text())
    for name, sp in plan["splits"].items():
        r = sp["real"]
        if "stride" in r:
            continue
        n = total(r["split"], r["source"])
        r["stride"] = max(1, n // int(r["target"]))
        sp["periods"] = -(-n // r["stride"])
        sp["pool_periods"] = n
        print(name, "pool", n, "stride", r["stride"], "periods", sp["periods"])
    Path(out).write_text(json.dumps(plan, indent=1) + "\n")


def info(plan_file: str, split: str, start: str, n: str, out: str) -> None:
    sp = json.loads(Path(plan_file).read_text())["splits"][split]
    res = {}
    for p, whole in sf.real_periods(sp["real"], sp["ranges"], int(start), int(n), False):
        if len(p.t) > 1440:
            continue
        course = np.unwrap(np.arctan2(p.tgt[:, 2], p.tgt[:, 3]))
        rng = np.hypot(p.tgt[:, 0] - p.own[:, 0], p.tgt[:, 1] - p.own[:, 1])
        res[f"{split}-{p.ordinal}"] = {
            "class": whole.meta.get("vessel_class"),
            "derived_manoeuvres": len(whole.meta["manoeuvres"]),
            "speed_mps": float(np.median(np.hypot(p.tgt[:, 2], p.tgt[:, 3]))),
            "course_moved_deg": float(np.degrees(np.sum(np.abs(np.diff(course[::12]))))),
            "course_net_deg": float(np.degrees(abs(course[-1] - course[0]))),
            "range0_m": float(rng[0]),
            "range_mean_m": float(np.mean(rng)),
            "ownship_turns": int(len(p.own_turns)),
        }
    Path(out).write_text(json.dumps(res))


if __name__ == "__main__":
    {"resolve": resolve, "info": info}[sys.argv[1]](*sys.argv[2:])
