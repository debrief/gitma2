"""Motion by ship type (owner 2026-12-25): the target-manoeuvre statistics of
``real_prior_fit.py``, per AIS vessel class, on the training days of a pool.

Per class: periods, manoeuvres per 2 hours, share of periods with none, turn sizes and rates,
speeds and speed changes, the gap between manoeuvres, and how far the course of a period
without a derived manoeuvre drifts over its 2 hours. Writes one ranges file per class (Annex
B's ranges with that class's target statistics, as ``configs/real/real-ranges.json`` is for all
classes together) and a summary. Statistics inherit the derivation's blind spots (spec 049's
panel: turns under about 0.12 deg/s or 25 deg are missed).

    uv run python scripts/research/type_prior_fit.py --source sprint --out-dir experiments/<id> \
        --ranges-dir configs/real/types [--extra real/ais-warship --min-periods 200]
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import pickle
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from tma2.real import segment, track
from tma2.real.split import days


def pct(x: list[float], ps: tuple[float, ...]) -> list[float]:
    return [float(v) for v in np.percentile(np.asarray(x, np.float64), ps)] if x else []


class Acc:
    def __init__(self) -> None:
        self.periods = self.quiet = 0
        self.seconds = 0.0
        self.kinds = {"course": 0, "speed": 0, "both": 0}
        self.angle: list[float] = []
        self.rate: list[float] = []
        self.dv: list[float] = []
        self.acc: list[float] = []
        self.gaps: list[float] = []
        self.speed: list[float] = []
        self.drift: list[float] = []
        self.vessels: set[str] = set()

    def add(self, key: str, tgt: np.ndarray, seg: segment.SegSettings) -> None:
        self.periods += 1
        self.vessels.add(key.split("/")[-1])
        dt = float(tgt[1, 0] - tgt[0, 0])
        self.seconds += float(tgt[-1, 0] - tgt[0, 0])
        self.speed += list(tgt[::60, 4])
        ms = segment.derive(tgt, seg)
        if not ms:
            self.quiet += 1
            c = np.unwrap(tgt[:, 3])
            self.drift.append(float(abs(c[-1] - c[0])))
        for m in ms:
            self.kinds[m["kind"]] += 1
            dur = max((m["end_index"] - m["start_index"]) * dt, dt)
            if m["kind"] in ("course", "both"):
                self.angle.append(abs(m["course_change_rad"]))
                self.rate.append(abs(m["course_change_rad"]) / dur)
            if m["kind"] in ("speed", "both"):
                self.dv.append(abs(m["speed_change_mps"]))
                self.acc.append(abs(m["speed_change_mps"]) / dur)
        st = [m["start_time_s"] for m in ms]
        self.gaps += list(np.diff(st)) if len(st) > 1 else []

    def pool(self, o: Acc) -> None:
        self.periods, self.quiet = self.periods + o.periods, self.quiet + o.quiet
        self.seconds += o.seconds
        for k in self.kinds:
            self.kinds[k] += o.kinds[k]
        for k in ("angle", "rate", "dv", "acc", "gaps", "speed", "drift"):
            getattr(self, k).extend(getattr(o, k))
        self.vessels |= o.vessels

    def summary(self) -> dict[str, Any]:
        total = sum(self.kinds.values())
        return {
            "periods": self.periods, "vessels": len(self.vessels),
            "hours": self.seconds / 3600.0, "manoeuvres": total,
            "per_2h": 7200.0 * total / max(self.seconds, 1.0),
            "quiet_share": self.quiet / max(self.periods, 1),
            "kinds": {k: v / max(total, 1) for k, v in self.kinds.items()},
            "angle_deg": [float(np.degrees(v)) for v in pct(self.angle, (25, 50, 75, 95))],
            "turn_rate_deg_s": [float(np.degrees(v)) for v in pct(self.rate, (5, 50, 95))],
            "dv_mps": pct(self.dv, (50, 95)), "acc_mps2": pct(self.acc, (5, 95)),
            "gap_s": pct(self.gaps, (25, 50, 75)),
            "speed_mps": pct(self.speed, (1, 50, 99)),
            "quiet_drift_deg": [float(np.degrees(v)) for v in pct(self.drift, (50, 90))],
        }  # fmt: skip

    def ranges(self, base: dict[str, Any], seg: segment.SegSettings, name: str) -> dict[str, Any]:
        total = sum(self.kinds.values())
        leg = self.seconds / max(total, 1)
        out = dict(base)
        out.update({
            "target_leg_length_s": {
                "mean": leg, "sd": leg,
                "min": max(float(np.min(self.gaps)), 300.0) if self.gaps else 300.0,
            },
            "target_change_kind_weights": {k: v / total for k, v in self.kinds.items()},
            "target_manoeuvre_angle_abs_rad": {
                "min": float(seg.min_angle_rad), "max": pct(self.angle, (95,))[0],
            },
            "target_turn_rate_rad_s": dict(zip(("min", "max"), pct(self.rate, (5, 95)), strict=True)),
            "target_speed_change_abs_mps": {
                "min": float(seg.min_dv_mps), "max": pct(self.dv, (95,))[0],
            },
            "target_speed_change_rate_mps2": dict(zip(("min", "max"), pct(self.acc, (5, 95)), strict=True)),
            "target_speed_mps": dict(zip(("min", "max"), pct(self.speed, (1, 99)), strict=True)),
        })  # fmt: skip
        out["description"] = (
            f"Motion by ship type: Annex B's ranges with the target's manoeuvre statistics "
            f"fitted to the {name} tracks of the pool's training days by "
            f"scripts/research/type_prior_fit.py ({self.periods} periods)."
        )
        return out


def fold_of(mmsi: str) -> str:
    """ "test" for a third of vessels (by a hash of the identifier), "fit" for the rest: the
    military-flagged days are all training days, so their vessels are split instead."""
    h = hashlib.sha256(f"gitma2-typefold:{mmsi}".encode()).digest()
    return "test" if h[0] % 3 == 0 else "fit"


def extra_classes(path: Path) -> dict[str, str]:
    """mmsi -> class for a day of military-flagged (35) and law-enforcement (55) vessels: a
    vessel calling itself a submarine (on the surface: it is on AIS); military of 100 m or more
    (major warship) and under 100 m (minor warship); law enforcement (patrol). Military vessels
    that state no length are left out."""
    seen: dict[str, tuple[str, str, str]] = {}
    with gzip.open(path, "rt") as h:
        for r in csv.DictReader(h):
            if r["vessel_type"]:
                seen[r["mmsi"]] = (r["vessel_type"], r["length"], r["vessel_name"])
    out = {}
    for m, (t, ln, name) in seen.items():
        try:
            length = float(ln)
        except ValueError:
            length = 0.0
        if "SUBMARINE" in name.upper():
            out[m] = "submarine-surfaced"
        elif int(float(t)) == 55:
            out[m] = "patrol"
        elif length >= 100.0:
            out[m] = "major-warship"
        elif length > 0.0:
            out[m] = "minor-warship"
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--source", default="sprint")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--ranges-dir")
    p.add_argument("--extra", help="a folder of military-flagged days, read in place of the pool")
    p.add_argument("--min-periods", type=int, default=200)
    p.add_argument("--fold", help="with --extra: only vessels of this fold (fit or test)")
    p.add_argument("--part", help="i/n: every n-th day from the i-th, stored for --merge")
    p.add_argument("--merge", nargs="*", help="parts to pool in place of reading days")
    a = p.parse_args()
    base = json.loads(Path("configs/timelate/tl-ranges.json").read_text())
    seg = segment.SegSettings()
    acc: dict[str, Acc] = defaultdict(Acc)
    files = [(f, None) for f in days("train", source=a.source)]
    if a.extra:
        files = [(f, extra_classes(f)) for f in sorted(Path(a.extra).glob("2*.csv.gz"))]
    if a.part:
        i, n = (int(x) for x in a.part.split("/"))
        files = files[i::n]
    for part in a.merge or []:
        for k, v in pickle.loads(Path(part).read_bytes()).items():
            acc[k].pool(v)
    for f, tag in [] if a.merge else files:
        for r in track.read_day(f):
            ps, _ = track.periods(r)
            mmsi = r.key.split("/")[-1]
            cls = r.vclass if tag is None else tag.get(mmsi)
            if tag is not None and a.fold and fold_of(mmsi) != a.fold:
                continue
            for pp in ps if cls else []:
                acc[cls].add(r.key, pp.tgt, seg)
                if tag is None:
                    acc["all"].add(r.key, pp.tgt, seg)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if a.part:
        (out / f"part{a.part.replace('/', 'of')}.pkl").write_bytes(pickle.dumps(dict(acc)))
        return
    res = {k: v.summary() for k, v in sorted(acc.items())}
    (out / "types.json").write_text(json.dumps(res, indent=1) + "\n")
    if a.ranges_dir:
        Path(a.ranges_dir).mkdir(parents=True, exist_ok=True)
        for k, v in acc.items():
            if v.periods >= a.min_periods and k != "all":
                Path(a.ranges_dir, f"{k}.json").write_text(
                    json.dumps(v.ranges(base, seg, k), indent=1) + "\n"
                )
    lines = ["| class | vessels | periods | manoeuvres per 2 h | periods with none | "
             "turn deg (25/50/75/95%) | turn rate deg/s (5/50/95%) | speed m/s (1/50/99%) | "
             "course drift of a quiet period, deg (50/90%) |", "|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    f1 = lambda xs: " / ".join(f"{x:.1f}" for x in xs)  # noqa: E731
    f2 = lambda xs: " / ".join(f"{x:.2f}" for x in xs)  # noqa: E731
    for k, s in res.items():
        lines.append(
            f"| {k} | {s['vessels']} | {s['periods']} | {s['per_2h']:.2f} | "
            f"{s['quiet_share']:.2f} | {f1(s['angle_deg'])} | {f2(s['turn_rate_deg_s'])} | "
            f"{f1(s['speed_mps'])} | {f1(s['quiet_drift_deg'])} |"
        )
    (out / "types.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
