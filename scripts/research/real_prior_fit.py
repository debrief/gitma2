"""Spec 049 T012 and US-4: Annex B's manoeuvre statistics against the development tracks', and
a ranges file whose target statistics are fitted to those tracks (the prior `ctl`'s search
reads through `ManoeuvrePrior.from_ranges`).

Development days only. Leg length is censored by the 2-hour period: its mean is the underway
time over the number of derived manoeuvres, its sd is set equal to the mean (an exponential's),
and its minimum is the shortest observed gap between manoeuvres. Bounded quantities take their
5th and 95th percentiles; the course-change floor is the derivation's 10°. Range, ownship and
noise keys are Annex B's (`configs/timelate/tl-ranges.json`).

    uv run python scripts/research/real_prior_fit.py --out-ranges configs/real/real-ranges.json \
        --out-dir experiments/20261204-real-prior
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
from typing import Any

import numpy as np

from tma2.real import segment, track
from tma2.real.ais import split_of


def q(x: list[float], lo: float = 5, hi: float = 95) -> dict[str, float]:
    a = np.asarray(x, dtype=np.float64)
    return {"min": float(np.percentile(a, lo)), "max": float(np.percentile(a, hi))}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out-ranges", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--split", default="development")
    a = p.parse_args()
    sel = json.loads(Path("configs/real/selection.json").read_text())
    R = json.loads(Path("configs/timelate/tl-ranges.json").read_text())
    seg = segment.SegSettings()
    n_per, seconds = 0, 0.0
    angle, rate, dv, acc, gaps, speed = [], [], [], [], [], []
    kinds = {"course": 0, "speed": 0, "both": 0}
    for f in sorted(glob.glob("real/ais/2*.csv.gz")):
        if split_of(sel["salt"] + ":day", Path(f).name[:10], sel["split_shares"]) != a.split:
            continue
        for r in track.read_day(f):
            ps, _ = track.periods(r)
            for pp in ps:
                n_per += 1
                dt = float(pp.tgt[1, 0] - pp.tgt[0, 0])
                seconds += float(pp.tgt[-1, 0] - pp.tgt[0, 0])
                speed += list(pp.tgt[::60, 4])
                ms = segment.derive(pp.tgt, seg)
                for m in ms:
                    kinds[m["kind"]] += 1
                    dur = max((m["end_index"] - m["start_index"]) * dt, dt)
                    if m["kind"] in ("course", "both"):
                        angle.append(abs(m["course_change_rad"]))
                        rate.append(abs(m["course_change_rad"]) / dur)
                    if m["kind"] in ("speed", "both"):
                        dv.append(abs(m["speed_change_mps"]))
                        acc.append(abs(m["speed_change_mps"]) / dur)
                st = [m["start_time_s"] for m in ms]
                gaps += list(np.diff(st)) if len(st) > 1 else []
    total = sum(kinds.values())
    leg_mean = seconds / max(total, 1)
    fitted: dict[str, Any] = {
        "target_leg_length_s": {
            "mean": leg_mean,
            "sd": leg_mean,
            "min": max(float(np.min(gaps)), 300.0) if gaps else 300.0,
        },
        "target_change_kind_weights": {k: v / total for k, v in kinds.items()},
        "target_manoeuvre_angle_abs_rad": {
            "min": float(seg.min_angle_rad),
            "max": q(angle)["max"],
        },
        "target_turn_rate_rad_s": q(rate),
        "target_speed_change_abs_mps": {"min": float(seg.min_dv_mps), "max": q(dv)["max"]},
        "target_speed_change_rate_mps2": q(acc),
        "target_speed_mps": q(speed, 1, 99),
    }
    ranges = dict(R)
    ranges.update(fitted)
    ranges["description"] = (
        "Spec 049 T012: Annex B's ranges with the target's manoeuvre statistics fitted to the "
        "development tracks of real/ais/ by scripts/research/real_prior_fit.py."
    )
    Path(a.out_ranges).write_text(json.dumps(ranges, indent=1) + "\n")
    cmp = {
        "periods": n_per,
        "hours": seconds / 3600.0,
        "manoeuvres": total,
        "per_2h": {
            "real": 7200.0 * total / seconds,
            "annex_b": 7200.0 / R["target_leg_length_s"]["mean"],
        },
        "annex_b": {k: R[k] for k in fitted},
        "real": fitted,
        "real_quartiles": {
            "angle_deg": [float(np.degrees(v)) for v in np.percentile(angle, [25, 50, 75])],
            "turn_rate_deg_s": [float(np.degrees(v)) for v in np.percentile(rate, [25, 50, 75])],
            "dv_mps": [float(v) for v in np.percentile(dv, [25, 50, 75])] if dv else None,
            "gap_s": [float(v) for v in np.percentile(gaps, [25, 50, 75])] if gaps else None,
        },
    }
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(cmp, indent=1) + "\n")
    print(json.dumps(cmp, indent=1))


if __name__ == "__main__":
    main()
