"""Spec 042: a development or test record's ``tables.md`` from its ``summary.json``.

Usage: ``uv run python scripts/research/tl11_tables.py experiments/<record>``."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def _ratio(c: dict[str, Any], q: str) -> str:
    if q not in c:
        return "–"
    d = c[q]
    return (
        f"{d['geometric_mean']:.2f} [{d['lo']:.2f}, {d['hi']:.2f}] (median {d['median_ratio']:.2f})"
    )


def _rate(row: dict[str, Any], k: str) -> str:
    return "–" if row[k]["n"] == 0 else f"{row[k]['rate']:.3f} ({row[k]['n']})"


def main() -> None:
    folder = Path(sys.argv[1])
    s = json.loads((folder / "summary.json").read_text())
    out = ["# Tables (generated from summary.json by scripts/research/tl11_tables.py)", ""]
    for split, r in s["splits"].items():
        out += [
            f"## {split} ({r['periods']} periods)",
            "",
            "| system | ctl ÷ system range | course | speed | false on held course "
            "| one-manoeuvre called quiet | first right | declared right | s/period |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        for name, row in r["systems"].items():
            c = row.get("ctl_over_system") or {}
            out.append(
                f"| {name} | {_ratio(c, 'range')} | {_ratio(c, 'course')} | {_ratio(c, 'speed')} "
                f"| {_rate(row, 'false_on_quiet')} | {_rate(row, 'one_called_quiet')} "
                f"| {_rate(row, 'first_right')} | {_rate(row, 'declared_right')} "
                f"| {row['seconds_median']:.0f} |"
            )
        out.append("")
    if s.get("rule"):
        out += ["## Rule", "", "```", json.dumps(s["rule"], indent=1), "```", ""]
    (folder / "tables.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
