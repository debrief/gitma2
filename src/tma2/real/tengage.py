"""Overnight AIS model (2026-12-08): engagements around banked real target tracks, for training.

``real.engage`` and ``real.wander.wander_twin`` with three changes for a training stream:

- the target comes from a ``real.tbank`` bank (no AIS files at training time);
- the ownship does not keep range: the engagement config sets ``range_low_m`` to 0 and
  ``range_high_m`` to infinity, so every leg is planned on the bearing alone. The long
  simulator's ownship sprints or opens when the *true* range leaves 3 to 25 km, which a network
  that sees the ownship's track could read as range information that a real ownship does not
  have (``configs/regress/ais-engage.json``);
- the real engagement skips the Annex B twin and reads its manoeuvre spans from the bank.

Draws follow ``real.engage.engage`` in order (ownship speed, turn rate, range, bearing, dropout,
then the ownship's legs and the bearing noise), from ``derive_seed(seed, index)``.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

import numpy as np

from tma2.long.sim import H
from tma2.real.engage import _assemble, _fine
from tma2.real.track import TrackPeriod
from tma2.sim.prng import create_rng, derive_seed, log_uniform, uniform

DT = 5.0


@lru_cache(maxsize=4)
def wander_bank(path: str) -> np.ndarray:
    from tma2.real.wander import load_bank

    return load_bank(path)[0]


def _period(tgt4: np.ndarray, vclass: str = "other") -> TrackPeriod:
    t = np.arange(tgt4.shape[0], dtype=np.float64) * DT
    tgt = np.column_stack([t, tgt4.astype(np.float64)])
    return TrackPeriod("bank", vclass, 0.0, tgt, np.zeros((0, 3)), 0.0)


def real(
    tgt4: np.ndarray,
    spans: np.ndarray,
    index: int,
    seed: int,
    cfg: dict[str, Any],
    R: dict[str, Any],
) -> dict[str, Any]:
    """One engagement around a banked real track. Returns own [S, 2] (x, y), tgt [S, 4]
    (x, y, course, speed), bearing [S], valid [S], man [S], sigma, samples."""
    sigma = float(cfg["noise_sigma_rad"])
    osc = cfg["ownship"]
    s = create_rng(np.uint64(derive_seed(np.uint64(seed), index)))
    v_own = uniform(s, R["ownship_speed_mps"]["min"], R["ownship_speed_mps"]["max"])
    turn_rate = uniform(s, R["ownship_turn_rate_rad_s"]["min"], R["ownship_turn_rate_rad_s"]["max"])
    rr = cfg["target_range0_m"]
    r0 = log_uniform(s, rr["min"], rr["max"])
    b0 = uniform(s, 0.0, 2.0 * math.pi)
    dropout = uniform(s, R["dropout_fraction"]["min"], R["dropout_fraction"]["max"])
    x0, y0 = r0 * math.sin(b0), r0 * math.cos(b0)
    fx, fy, fc, fv, n = _fine(_period(tgt4).tgt)
    own, tgt, obs, _ = _assemble(
        s, osc, n, DT, v_own, turn_rate, fx + x0, fy + y0, fc, fv, sigma, dropout
    )
    m = np.zeros(own.shape[0], dtype=bool)
    for a, b in spans:
        m[max(int(a), 0) : min(int(b) + 1, own.shape[0])] = True
    return _out(own, tgt, obs, m, sigma)


def wander(
    tgt4: np.ndarray, index: int, seed: int, cfg: dict[str, Any], Rt: dict[str, Any], bank: str
) -> dict[str, Any]:
    """The calibrated wander twin (spec 052) of a banked track: its start state only."""
    from tma2.real.wander import wander_twin

    e = wander_twin(_period(tgt4), index, seed, cfg, Rt, bank=wander_bank(bank))
    m = np.zeros(e.own.shape[0], dtype=bool)
    for sp in e.meta["manoeuvres"]:
        m[max(sp["start_index"], 0) : min(sp["end_index"] + 1, e.own.shape[0])] = True
    return _out(e.own, e.tgt, e.obs, m, float(cfg["noise_sigma_rad"]))


def _out(own: Any, tgt: Any, obs: Any, man: Any, sigma: float) -> dict[str, Any]:
    assert abs(own[1, 0] - DT) < 1e-9 and H > 0
    return {
        "own": own[:, 1:3],
        "tgt": tgt[:, 1:5],
        "bearing": obs[:, 1],
        "valid": obs[:, 2] != 0,
        "man": man,
        "sigma": sigma,
        "samples": own.shape[0],
    }
