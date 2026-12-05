"""Spec 049: draw the AIS source days (one per fortnight of 2025) for configs/real/selection.json.

Drawn by a hash of the salt and the fortnight's index, before any track is looked at.
Usage: uv run python scripts/research/real_days.py configs/real/selection.json
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from tma2.real.ais import unit_hash


def days(
    salt: str,
    year: int,
    fortnights: int,
    per_fortnight: int = 1,
    exclude: frozenset[str] = frozenset(),
) -> list[str]:
    """``per_fortnight`` distinct days in each fortnight; the first draw is the same whatever
    ``per_fortnight`` is (later draws were added on 2026-12-03 when the yield fell short).
    ``exclude`` (spec 052's fresh pool): days already fetched are skipped by drawing again."""
    start = dt.date(year, 1, 1)

    def day(k: int, o: int) -> str:
        return (start + dt.timedelta(days=14 * k + o)).isoformat()

    out = []
    for k in range(fortnights):
        offs: list[int] = []
        j = 0
        while len(offs) < per_fortnight:
            o = int(
                (
                    unit_hash(salt + ":fortnight", k)
                    if j == 0
                    else unit_hash(salt + ":fortnight", k, j)
                )
                * 14
            )
            j += 1
            if o not in offs and day(k, o) not in exclude:
                offs.append(o)
        out += [day(k, o) for o in offs]
    return sorted(out)


if __name__ == "__main__":
    p = Path(sys.argv[1])
    cfg = json.loads(p.read_text())
    exclude: frozenset[str] = frozenset()
    for other in cfg.get("exclude_days_of", []):
        exclude |= frozenset(json.loads(Path(other).read_text())["days"])
    cfg["days"] = days(
        cfg["salt"],
        int(cfg["year"]),
        int(cfg["fortnights"]),
        int(cfg.get("per_fortnight", 1)),
        exclude,
    )
    p.write_text(json.dumps(cfg, indent=1) + "\n")
    print(cfg["days"])
