"""The learned-proposer runner (development): its ``ctl`` is ``carry.solve_ctl``, a proposal
that is ``ctl``'s own answer changes nothing, and the union never has less evidence."""

from __future__ import annotations

import numpy as np

from tma2.timelate.arc import arc_states
from tma2.timelate.carry import solve_ctl
from tma2.timelate.run13 import propose

from .test_robust import SETTINGS, THETA, _priors, _problem

SET = {**SETTINGS, "score_every": 6}


def test_ctl_is_solve_ctl_and_union_is_at_least_as_good() -> None:
    pb = _problem()
    priors = _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    none = np.zeros((0, 2))
    a = solve_ctl(pb, priors, nan, none, SET)
    assert a is not None
    # a proposal: the true track with no manoeuvre (what a perfect model would say here)
    truth = arc_states(THETA, pb[0], none)
    systems, tracks, info = propose(pb, priors, nan, none, SET, {"p": (truth, none)})
    assert np.array_equal(tracks["ctl"], a[0])
    assert np.array_equal(np.asarray(systems["ctl"]["spans"]).reshape(-1, 2), a[1])
    assert systems["u-p"]["best_evidence"] >= systems["ctl"]["best_evidence"] - 1e-9
    assert set(systems) == {"ctl", "u-p", "m-p"}
    assert info["proposals"]["p"]["spans"] == []
    assert systems["m-p"]["seconds"] >= 0.0


def test_a_broken_proposal_falls_back_to_ctl() -> None:
    pb = _problem()
    priors = _priors()
    nan = np.full((pb[0].size, 4), np.nan)
    none = np.zeros((0, 2))
    systems, tracks, _ = propose(pb, priors, nan, none, SET, {"p": (nan, none)})
    assert np.array_equal(tracks["u-p"], tracks["ctl"])
    assert systems["m-p"].get("failed") is True
