"""Real periods of a split, by ordinal (spec 049, task T010).

Ordinals run over the split's days in date order, each day's vessels in key order and each
vessel's periods in time. Counting needs no fitting (``track.starts``), so a shard builds only
its own periods.
"""

from __future__ import annotations

import glob
import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tma2.long.sim import Engagement
from tma2.real import engage, track
from tma2.real.ais import split_of

if TYPE_CHECKING:
    from tma2.timelate.periods import Period

AIS = Path("real/ais")
# Addendum 1 (decision record, 2026-12-04, before any validation result was read): a period whose
# derived table holds more manoeuvres than the search may declare (max_manoeuvres 10) is left
# out, real and twin together. One such validation period (17) did not finish in a CI job's six
# hours.
MAX_DERIVED = 10


SOURCES = {  # spec 052: a fresh pool of days beside spec 049's
    "049": (Path("configs/real/selection.json"), AIS),
    "052": (Path("configs/real/selection-052.json"), Path("real/ais-052")),
    # note 20 (research sprint): a larger pool, raw rows on the results branch only
    "sprint": (Path("configs/real/selection-sprint.json"), Path("real/ais-sprint")),
    # Danish tracks check (2027-01-01): Danish Maritime Authority days reshaped by real.aisdk;
    # fetched inside the run that reads them, never committed
    "dk": (Path("configs/real/selection-dk.json"), Path("real/ais-dk")),
}


def days(split: str, root: Path = Path("."), source: str = "049") -> list[Path]:
    sel_path, ais = SOURCES[source]
    sel = json.loads((root / sel_path).read_text())
    out = []
    for f in sorted(glob.glob(str(root / ais / "2*.csv.gz"))):
        if split_of(sel["salt"] + ":day", Path(f).name[:10], sel["split_shares"]) == split:
            out.append(Path(f))
    return out


def manifest_digest(root: Path = Path("."), source: str = "049") -> str:
    return hashlib.sha256((root / SOURCES[source][1] / "manifest.json").read_bytes()).hexdigest()


def track_periods(
    split: str,
    start: int,
    count: int,
    root: Path = Path("."),
    stride: int = 1,
    source: str = "049",
) -> list[Any]:
    """[(ordinal, TrackPeriod)] for ordinals start … start + count − 1 of the split. With a
    stride, ordinal k is the split's period k × stride, so a sample spreads over every day."""
    out: list[Any] = []
    j = 0
    end = (start + count) * stride

    def picked(g: int) -> bool:
        return g % stride == 0 and start <= g // stride < start + count

    for f in days(split, root, source):
        for r in track.read_day(f):
            st = track.starts(r)
            mine = {t for i, t in enumerate(st) if picked(j + i)}
            if mine:
                ps, _ = track.periods(r, only=mine)
                for p in ps:
                    out.append(((j + st.index(p.t0)) // stride, p))
            j += len(st)
            if j >= end:
                return out
    return out


def periods(
    split: str,
    kind: str,
    start: int,
    count: int,
    config: dict[str, Any],
    R: dict[str, Any],
    stride: int = 1,
    source: str = "049",
    bank: str | None = None,
    twin_ranges: str | None = None,
) -> list[Period]:
    """Time-late periods (whole 2-hour engagements) of the real targets, their Annex B twins or
    their wander twins (spec 052)."""
    from tma2.timelate.periods import Period

    if kind not in ("real", "twin", "wander"):
        raise ValueError(f"kind {kind!r}: real, twin or wander")
    out = []
    for ordinal, tp in track_periods(split, start, count, stride=stride, source=source):
        real, twin = engage.engage(tp, ordinal, int(config["seed"]), config, R)
        if len(real.meta["manoeuvres"]) > MAX_DERIVED:
            continue
        e: Engagement = real if kind == "real" else twin
        Rt = R
        if twin_ranges and kind != "real":  # spec 052's calibration: the twin's plan from
            # another ranges file (only its target_* keys differ, so the draws before the plan,
            # and the real engagement, are unchanged)
            Rt = json.loads(Path(twin_ranges).read_text())
            e = engage.engage(tp, ordinal, int(config["seed"]), config, Rt)[1]
        if kind == "wander":  # spec 052: the twin with real development wander
            from tma2.real.wander import load_bank, wander_twin

            b = load_bank(bank)[0] if bank else None  # spec 052's calibration: another bank
            e = wander_twin(tp, ordinal, int(config["seed"]), config, Rt, bank=b)
        out.append(Period(ordinal, e.meta, e.own, e.tgt, e.obs, 0, e.samples, e.dt))
    return out
