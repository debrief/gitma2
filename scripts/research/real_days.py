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


def days(salt: str, year: int, fortnights: int, per_fortnight: int = 1) -> list[str]:
    """``per_fortnight`` distinct days in each fortnight; the first draw is the same whatever
    ``per_fortnight`` is (later draws were added on 2026-12-03 when the yield fell short)."""
    start = dt.date(year, 1, 1)
    out = []
    for k in range(fortnights):
        offs = [int(unit_hash(salt + ":fortnight", k) * 14)]
        j = 1
        while len(offs) < per_fortnight:
            o = int(unit_hash(salt + ":fortnight", k, j) * 14)
            j += 1
            if o not in offs:
                offs.append(o)
        out += [(start + dt.timedelta(days=14 * k + o)).isoformat() for o in offs]
    return sorted(out)


if __name__ == "__main__":
    p = Path(sys.argv[1])
    cfg = json.loads(p.read_text())
    cfg["days"] = days(
        cfg["salt"], int(cfg["year"]), int(cfg["fortnights"]), int(cfg.get("per_fortnight", 1))
    )
    p.write_text(json.dumps(cfg, indent=1) + "\n")
    print(cfg["days"])
