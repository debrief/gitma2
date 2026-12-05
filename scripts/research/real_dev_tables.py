"""Spec 049 T006/T008 on the development split: periods built and manoeuvres derived, by class.

Reads only the development days of the committed raw subset (real/ais/). Development work; no
registered result. Usage: uv run python scripts/research/real_dev_tables.py --out <dir>
"""

from __future__ import annotations

import argparse
import glob
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from tma2.real import segment, track
from tma2.real.ais import split_of


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--split", default="development")
    a = p.parse_args()
    sel = json.loads(Path("configs/real/selection.json").read_text())
    per: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"periods": 0, "resid": [], "n_man": [], "angles": [], "dv": [], "legs": []}
    )
    counts: dict[str, int] = defaultdict(int)
    for f in sorted(glob.glob("real/ais/2*.csv.gz")):
        day = Path(f).name[:10]
        if split_of(sel["salt"] + ":day", day, sel["split_shares"]) != a.split:
            continue
        for r in track.read_day(f):
            ps, c = track.periods(r)
            for k, v in c.items():
                counts[k] += v
            for pp in ps:
                d = per[pp.vclass]
                d["periods"] += 1
                d["resid"].append(pp.resid_m)
                ms = segment.derive(pp.tgt)
                d["n_man"].append(len(ms))
                d["angles"] += [abs(np.degrees(m["course_change_rad"])) for m in ms]
                d["dv"] += [abs(m["speed_change_mps"]) for m in ms]
                ends = [0.0] + [m["start_time_s"] for m in ms]
                d["legs"] += list(np.diff(ends)[1:]) if len(ms) > 1 else []
    rows = {}
    for cls, d in sorted(per.items()):
        n = np.asarray(d["n_man"])
        rows[cls] = {
            "periods": d["periods"],
            "resid_m_median": float(np.median(d["resid"])),
            "manoeuvres_per_period_mean": float(n.mean()),
            "share_none": float((n == 0).mean()),
            "share_3_or_more": float((n >= 3).mean()),
            "course_change_deg_quartiles": [
                float(q) for q in np.percentile(d["angles"], [25, 50, 75])
            ]
            if d["angles"]
            else None,
            "speed_change_mps_median": float(np.median(d["dv"])) if d["dv"] else None,
            "leg_s_quartiles": [float(q) for q in np.percentile(d["legs"], [25, 50, 75])]
            if d["legs"]
            else None,
        }
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {"split": a.split, "counts": dict(counts), "by_class": rows}
    (out / f"{a.split}-tables.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
