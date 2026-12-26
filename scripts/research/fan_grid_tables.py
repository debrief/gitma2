"""Spec 055: the fan bands before and after the second repair, from the stored grid.

    python scripts/research/fan_grid_tables.py experiments/20261223-fan-bands/grid

Each file holds, per period, the share of display times a band held the truth under every setting
tried (``FAN_GRID=1 node scripts/research/fan_bands.mjs run``). Intervals: periods resampled.
"""

from __future__ import annotations

import json
import random
import statistics as st
import sys
from pathlib import Path

GROUPS = {
    "seed-412": {"turning targets": ("man2", "man2L"), "steady, bearings lost": ("quietL",)},
    "seed-413": {"turning targets": ("man2", "man2L"), "steady": ("quiet", "quietL"),
                 "turning, all four errors": ("man2A",), "busier targets": ("shift",)},
    "real": {"real ship tracks": ("real",)},
}  # fmt: skip
SETTINGS = (("s3 k1 h0x1", "3 (before)"), ("s12 k1 h0x1", "12"))


def boot(v: list[float], rng: random.Random) -> str:
    m = sorted(st.mean(rng.choices(v, k=len(v))) for _ in range(2000))
    return f"{st.mean(v):.2f} [{m[50]:.2f}, {m[1949]:.2f}]"


def main(folder: str) -> None:
    rng = random.Random(1)
    for name, groups in GROUPS.items():
        rows = json.loads((Path(folder) / f"{name}.json").read_text())
        print(f"\n**{name}**\n")
        print("| periods | softening | 90% range band held the truth | 50% band | half-width × ÷ "
              "| 90% course | 90% speed |\n|---|---|---|---|---|---|---|")  # fmt: skip
        for title, ids in groups.items():
            r = [x for x in rows if x["id"].split("-")[0] in ids]
            for key, label in SETTINGS:
                v = {k: [x["res"][key][k] for x in r] for k in r[0]["res"][key]}
                print(f"| {title}, {len(r)} | {label} | {boot(v['range'], rng)} "
                      f"| {st.mean(v['range50']):.2f} | {st.median(v['width']):.2f} "
                      f"| {boot(v['course'], rng)} | {boot(v['speed'], rng)} |")  # fmt: skip
        turning = [x for x in rows if x["id"].split("-")[0] in ("man2", "man2L")]
        if name == "seed-412":
            print(
                "\nEvery setting on the turning targets (range, course, speed, 50% band, width):\n"
            )
            for key in turning[0]["res"]:
                if key == "legs":
                    continue
                m = [st.mean(x["res"][key][k] for x in turning)
                     for k in ("range", "course", "speed", "range50")]  # fmt: skip
                w = st.median(x["res"][key]["width"] for x in turning)
                print(f"- `{key}`: {m[0]:.3f}, {m[1]:.3f}, {m[2]:.3f}, {m[3]:.3f}, {w:.3f}")


if __name__ == "__main__":
    main(sys.argv[1])
