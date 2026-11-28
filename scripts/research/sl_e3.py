"""Spec 040 E3: what the told-truth solve loses when its structure is altered.

    uv run python scripts/research/sl_e3.py <dir with <condition>/decomp.json> <out dir>

Reads tma2-rdecomp's paired readings (first ÷ second per engagement, geometric mean with an
engagement-bootstrap interval; above 1 the second is better) for every pair against T0, and
writes tables.md and summary.json: range, course and speed; the median per-engagement ratio and
the shares twice as good and twice as bad beside each mean; and range by thirds of the bound.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ORDER = (
    "T-shift-120", "T-shift-60", "T-shift+60", "T-shift+120", "T-shift+240",
    "T-len60", "T-len120", "T-len240", "T-jitter30", "T-jitter60",
    "T-det", "T-bounds", "T-det-bounds", "cut-ctl", "c2-edit", "c2-robust", "one_leg",
)  # fmt: skip


def _cell(v: dict[str, Any]) -> str:
    return f"{v['ratio']:.3f} [{v['lo']:.3f}, {v['hi']:.3f}]"


def main() -> int:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    lines = ["# E3: altered structure against the told-truth solve (T0)", "",
             "Each cell is system ÷ T0 per engagement (above 1: T0 better).", ""]  # fmt: skip
    summary: dict[str, Any] = {}
    for cdir in sorted(p for p in src.iterdir() if (p / "decomp.json").exists()):
        d = json.loads((cdir / "decomp.json").read_text())
        pairs = d["pairs"]["all"]
        thirds = dict(
            zip(("tight", "middle", "loose"), d["pairs"]["by_range_bound_third"], strict=True)
        )
        names = [n for n in ORDER if f"{n}/T0" in pairs]
        names += sorted(k[:-3] for k in pairs if k.endswith("/T0") and k[:-3] not in names)
        lines += [f"## {cdir.name}", "", f"Engagements {d['scenarios']}.", "",
                  "| system | range | median | twice as bad | twice as good | course | speed | "
                  + " | ".join(f"range, {t}" for t in thirds) + " |",
                  "|---|---|---|---|---|---|---|" + "---|" * len(thirds)]  # fmt: skip
        summary[cdir.name] = {}
        for n in names:
            v = pairs[f"{n}/T0"]
            r = v["range"]
            # the pair is system ÷ T0: "twice as good" for the second system is T0's
            by = [_cell(thirds[t][f"{n}/T0"]["range"]) if f"{n}/T0" in thirds[t] else "-"
                  for t in thirds]  # fmt: skip
            lines.append(
                f"| {n} | {_cell(r)} | {r['median_ratio']:.2f} | {r['share_twice_as_good']:.2f} | "
                f"{r['share_twice_as_bad']:.2f} | {_cell(v['course_deg'])} | "
                f"{_cell(v['speed_kt'])} | " + " | ".join(by) + " |"
            )
            summary[cdir.name][n] = {
                "all": v,
                "thirds": {t: thirds[t].get(f"{n}/T0") for t in thirds},
            }
        other = {k: v for k, v in pairs.items() if not k.endswith("/T0")}
        if other:
            lines += ["", "| other pair | range | course | speed |", "|---|---|---|---|"]
            lines += [f"| {k} | {_cell(v['range'])} | {_cell(v['course_deg'])} | "
                      f"{_cell(v['speed_kt'])} |" for k, v in sorted(other.items())]  # fmt: skip
        lines.append("")
    out.mkdir(parents=True, exist_ok=True)
    (out / "tables.md").write_text("\n".join(lines) + "\n")
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
