"""Spec 042: the following gate and the last look at "no manoeuvre"."""

from __future__ import annotations

import pytest

from tma2.headroom import follow, hard
from tma2.headroom.follow import Follow

PATH = [
    {"spans": [[10, 12], [40, 44]], "evidence": 9.0, "legs": -3.0, "state": [0, 0, 1, 1]},
    {"spans": [[10, 12]], "evidence": 6.0, "legs": -2.0, "state": [0, 0, 1, 1]},
    {"spans": [], "evidence": 3.0, "legs": -6.0, "state": [0, 0, 1, 1]},
]


def rec(scan: float | None = 30.0, share: float = 0.0, edited: int = 0) -> dict:  # type: ignore[type-arg]
    return {"path": PATH, "scan": {"whole": scan}, "share": share, "edited": edited}


def test_defaults_are_the_cut_control() -> None:
    for m, q in ((1.0, 0.01), (5.0, 0.5), (2.0, 0.0)):
        assert follow.declare(rec(), Follow(margin=m, quiet=q)) == hard.declare(rec(), m, q)


def test_the_last_look() -> None:
    # each step down costs 3, so the walk at margin 1 stops at once; "no manoeuvre" is 6 behind
    assert follow.declare(rec(), Follow(quiet=0.0)) == 0
    assert follow.declare(rec(), Follow(quiet=0.0, none_margin=5.0)) == 0
    assert follow.declare(rec(), Follow(quiet=0.0, none_margin=7.0)) == 2


def test_the_gate_follows_the_flags() -> None:
    s = Follow(quiet=0.0, t_lo=15.0, t_hi=100.0, share=0.4, edits=2)
    assert follow.declare(rec(30.0), s) == 0  # white-looking: 30 passes 15
    assert follow.declare(rec(10.0), s) == 2
    assert follow.declare(rec(30.0, share=0.5), s) == 2  # flagged: 30 does not pass 100
    assert follow.declare(rec(30.0, edited=2), s) == 2
    assert follow.declare(rec(30.0, edited=1, share=0.3), s) == 0
    assert follow.declare(rec(150.0, share=0.9, edited=9), s) == 0
    assert follow.declare(rec(None, share=0.9), s) == 0  # too short to scan: not gated
    assert follow.threshold(rec(), Follow()) is None
    assert follow.threshold(rec(share=0.9), Follow(t_lo=20.0, share=0.4)) == 20.0  # one level


def test_a_path_without_a_quiet_end_is_left_alone() -> None:
    r = {"path": PATH[:2], "scan": {"whole": 1.0}, "share": 0.9, "edited": 5}
    s = Follow(quiet=0.0, t_lo=15.0, t_hi=100.0, share=0.4, none_margin=50.0)
    assert follow.declare(r, s) == hard.declare(r, 1.0, 0.0)


def test_of_reads_a_plan_block() -> None:
    s = Follow.of({"none_margin": 5, "t_lo": 15, "t_hi": 115, "edits": 1})
    assert (s.none_margin, s.t_lo, s.t_hi, s.edits, s.share, s.margin) == (5, 15, 115, 1, None, 1.0)
    with pytest.raises(ValueError, match="tlo"):
        Follow.of({"tlo": 15})
