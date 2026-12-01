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


def test_scale_flag_and_normalised_scan() -> None:
    r = {**rec(60.0), "scale": 2.0, "rise": 1.6}
    assert follow.declare(r, Follow(quiet=0.0, t_lo=15.0, t_hi=100.0, scale=1.5)) == 2
    assert follow.declare(r, Follow(quiet=0.0, t_lo=15.0, t_hi=100.0, scale=2.5)) == 0
    assert follow.statistic(r, Follow(norm=True)) == 30.0
    assert follow.declare(r, Follow(quiet=0.0, t_lo=40.0, norm=True)) == 2  # 30 under 40
    assert follow.declare(r, Follow(quiet=0.0, t_lo=40.0)) == 0  # 60 passes
    assert follow.declare(r, Follow(quiet=0.0, t_lo=15.0, t_hi=100.0, rise=1.3)) == 2
    assert follow.declare(r, Follow(quiet=0.0, t_lo=15.0, t_hi=100.0, rise=1.8)) == 0


def test_error_state_reads_an_untold_sd() -> None:
    """Over several draws: white errors read a scale near 1 and no rise; at twice the stated sd
    a scale near 4 (a little under: editing at four stated sd trims the tails); a half
    Gauss-Markov error at the stated sd a scale near 1 with a rise; the same at 1.4 times the
    stated sd a scale near 2."""
    import numpy as np

    from tma2.references.classical import BearingData

    n, sigma = 600, np.deg2rad(1.0)
    t = np.arange(n) * 10.0
    smooth = 0.3 + 2e-4 * t  # a steady bearing rate: removed by second differences

    def state(noise: np.ndarray) -> dict[str, float]:
        d = BearingData(t=t, ox=np.zeros(n), oy=np.zeros(n), z=smooth + noise,
                        valid=np.ones(n, dtype=np.uint8), zig_index=0, sigma=float(sigma),
                        index=0)  # fmt: skip
        return follow.error_state(d, n - 1)

    got: dict[str, list[dict[str, float]]] = {"white": [], "two": [], "mix": [], "big": []}
    rho = np.exp(-10.0 / 60.0)
    for seed in range(8):
        rng = np.random.default_rng(seed)
        white = rng.normal(0.0, sigma, n)
        c = np.zeros(n)
        for i in range(1, n):
            c[i] = rho * c[i - 1] + rng.normal(0.0, sigma * np.sqrt(1 - rho * rho))
        mix = np.sqrt(0.5) * white + np.sqrt(0.5) * c
        for name, z in (("white", white), ("two", 2 * white), ("mix", mix), ("big", 1.4 * mix)):
            got[name].append(state(z))

    def mean(name: str, key: str) -> float:
        return float(np.mean([g[key] for g in got[name]]))

    assert 0.85 < mean("white", "scale") < 1.15 and 0.85 < mean("white", "rise") < 1.15
    assert 2.9 < mean("two", "scale") < 4.2
    assert 0.75 < mean("mix", "scale") < 1.2 and mean("mix", "rise") > 1.4
    assert 1.5 < mean("big", "scale") < 2.4
