"""Spec 042: a gate that follows the row's own estimate of the bearing errors, and a declaration
that always considers "no manoeuvre".

Both read one record of ``headroom.hard.cut_path`` (spec 041), which is not changed: the
elimination path, the split scan's maximum over the whole history on edited bearings, the number
of wild bearings edited out and the estimated share of the error that is correlated in time.
Nothing here reads the truth or is told the error condition.

* **The gate.** No manoeuvre is declared unless the scan reaches a threshold. The threshold is
  ``t_hi`` when the row's own estimates say the errors are not white (the correlated share is
  at least ``share`` or at least ``edits`` bearings were edited out), and ``t_lo`` otherwise.
  Spec 040 measured why two levels are needed: on targets that hold their course the scan's
  95th percentile is about 10 with white errors and over 100 with the primary mix.
* **The walk** down the path is the cut control's (``margin``, ``quiet``).
* **"No manoeuvre" is always considered.** The walk compares each history only with the next
  one; a history with several manoeuvres can stop it early (spec 041: two thirds of the false
  moments left carried two or more). So the declared history must also beat the path's last
  history, the one with no manoeuvre, by ``none_margin``.

What the flags can and cannot see is the study's question: a slow bias leaves no wild bearing
and no correlation at lags up to a minute, so it is not flagged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tma2.headroom.hard import _declared, _with_quiet


@dataclass(frozen=True)
class Follow:
    """The declaration's settings. The defaults are the cut control's: no gate, no last look."""

    margin: float = 1.0
    quiet: float = 0.01
    none_margin: float | None = None  # the declared history must beat "no manoeuvre" by this
    t_lo: float | None = None  # the scan threshold where the errors look white (None: no gate)
    t_hi: float | None = None  # and where they do not (None: t_lo)
    share: float | None = None  # flagged at this estimated correlated share (None: not used)
    edits: int | None = None  # flagged at this many edited bearings (None: not used)

    @classmethod
    def of(cls, cfg: dict[str, Any]) -> Follow:
        """From a plan's block. The block is the whole declaration (the walk's margin and quiet
        probability included); a key that is not a setting is refused, so a misspelt one cannot
        silently give the cut control."""
        unknown = sorted(set(cfg) - set(cls.__dataclass_fields__))
        if unknown:
            raise ValueError(f"not a declaration setting: {unknown}")
        return cls(**cfg)


def flagged(rec: dict[str, Any], s: Follow) -> bool:
    """Whether the row's own estimates say the bearing errors are not white."""
    by_share = s.share is not None and float(rec["share"]) >= s.share
    by_edits = s.edits is not None and int(rec["edited"]) >= s.edits
    return by_share or by_edits


def threshold(rec: dict[str, Any], s: Follow) -> float | None:
    if s.t_lo is None:
        return None
    return float(s.t_hi) if s.t_hi is not None and flagged(rec, s) else float(s.t_lo)


def declare(rec: dict[str, Any], s: Follow) -> int:
    """The index on the path of the declared history. A path that does not end with "no
    manoeuvre", or a history too short to scan, is declared as the cut control declares it."""
    path = rec["path"]
    last = len(path) - 1
    i = _declared(path, s.margin, s.quiet)
    if path[last]["spans"] or i == last:
        return i
    t = threshold(rec, s)
    stat = rec["scan"].get("whole")
    if t is not None and stat is not None and stat < t:
        return last
    if s.none_margin is not None:
        if _with_quiet(path[i], s.quiet) - _with_quiet(path[last], s.quiet) < s.none_margin:
            return last
    return i
