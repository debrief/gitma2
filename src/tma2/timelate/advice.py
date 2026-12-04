"""Spec 047: ownship advice from ``ctl``'s competing histories, and a continuation simulator to
score it.

A decision is made at the end of a period's history (row ``d`` of the period). Each policy
chooses one ownship leg for the next ``L`` rows: a turn of ``delta`` (signed, clockwise
positive) at the engagement's own turn rate, then a held course at the ownship's speed. The
continuation keeps the history's bearings, replaces the ownship after the decision by the
chosen leg, and draws the bearings after it from the target's true track with noise from a
stream seeded by the engagement's seed alone, so every policy sees the same noise draw at each
row (common random numbers). The dropout pattern is the engagement's.

The advice scores each menu leg by a Box and Hill discrimination: the candidates' predicted
bearings over the leg (each candidate carried on at constant velocity from its state at the
decision), their squared differences over the bearing variance summed over rows, weighted by
the product of the candidates' probabilities; plus the same quantity for the declared track's
range ghosts G = O + λ(T − O), λ in ``GHOSTS``, which reproduce the history's bearings exactly
until the ownship's velocity changes (research note 16).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from tma2.sim.prng import mix64, parse_seed

from .periods import Period

NOISE_STREAM = np.uint64(0x4A1D_C0DE_0047_5EED)  # the continuation's own bearing noise
POLICY_STREAM = np.uint64(0x0047_7A2D_0BAD_C0DE)  # the random-leg policy's draw
GHOSTS = (0.8, 1.25)
TURNS_DEG = (-120.0, -90.0, -60.0, -30.0, 30.0, 60.0, 90.0, 120.0)
LEAD_LAG_DEG = 60.0


@dataclass(frozen=True)
class Leg:
    name: str
    delta: float | None  # rad, clockwise positive; None = the engagement's own (scripted) leg


def menu(hold: bool) -> list[Leg]:
    legs = [Leg(f"turn{int(d):+d}", math.radians(d)) for d in TURNS_DEG]
    return ([Leg("hold", 0.0)] if hold else []) + legs


def ownship_leg(
    x0: float, y0: float, c0: float, v: float, rate: float, delta: float, dt: float, n: int
) -> np.ndarray:
    """[n, 5] (t from the decision, x, y, course, speed) for rows 1 … n after the decision: a
    turn of ``delta`` at ``rate`` rad/s, then a held course."""
    out = np.zeros((n, 5))
    turn_s = abs(delta) / rate if rate > 0 and delta != 0 else 0.0
    om = math.copysign(rate, delta) if turn_s > 0 else 0.0
    if turn_s > 0:
        r = v / om
        c1 = c0 + om * turn_s
        ex = x0 + r * (math.cos(c0) - math.cos(c1))
        ey = y0 + r * (math.sin(c1) - math.sin(c0))
    else:
        c1, ex, ey = c0, x0, y0
    for i in range(n):
        tau = (i + 1) * dt
        if tau < turn_s:
            c = c0 + om * tau
            x = x0 + (v / om) * (math.cos(c0) - math.cos(c))
            y = y0 + (v / om) * (math.sin(c) - math.sin(c0))
        else:
            c = c1
            x = ex + v * math.sin(c1) * (tau - turn_s)
            y = ey + v * math.cos(c1) * (tau - turn_s)
        out[i] = (tau, x, y, c % (2 * math.pi), v)
    return out


def noise(p: Period, n: int) -> np.ndarray:
    """The continuation's standard normal draws, one per engagement row (the same for every
    policy and every decision row in the engagement)."""
    s = int(mix64(np.uint64(parse_seed(str(p.meta["seed"]))) ^ NOISE_STREAM))
    return np.random.default_rng(s).standard_normal(n)


def decision_rows(p: Period, leg_rows: int, min_rows: int) -> int | None:
    """The history's length in period rows: the period itself, cut short where the engagement
    has fewer than ``leg_rows`` rows after it; None when under ``min_rows``."""
    d = min(p.rows, p.own.shape[0] - p.first - leg_rows)
    return d if d >= min_rows else None


def continue_period(p: Period, d: int, leg: Leg, leg_rows: int) -> Period:
    """The period's first ``d`` rows, then ``leg_rows`` rows of ``leg`` with fresh bearings."""
    k = p.first + d - 1  # the decision row in the engagement (the history's last)
    n_eng = p.own.shape[0]
    own = p.own.copy()
    obs = p.obs.copy()
    m = dict(p.meta)
    sl = slice(k + 1, k + 1 + leg_rows)
    if leg.delta is not None:
        rate = float(m["parameters"]["ownship_turn_rate_rad_s"])
        x0, y0, c0, v = (float(own[k, j]) for j in (1, 2, 3, 4))
        new = ownship_leg(x0, y0, c0, v, rate, leg.delta, p.dt, leg_rows)
        own[sl, 0] = own[k, 0] + new[:, 0]
        own[sl, 1:] = new[:, 1:]
        own[k + 1 + leg_rows :] = np.nan  # beyond the continuation: unused
        turns = [t for t in _engagement_turns(m) if t[1] <= k]
        if leg.delta != 0:
            turn_n = max(1, math.ceil(abs(leg.delta) / rate / p.dt))
            turns.append((k + 1, min(k + turn_n, k + leg_rows)))
        m["ownship_turns"] = [list(t) for t in turns]
    z = noise(p, n_eng)[sl]
    sigma = float(m["parameters"]["noise_sigma_rad"])
    dx = p.tgt[sl, 1].astype(np.float64) - own[sl, 1].astype(np.float64)
    dy = p.tgt[sl, 2].astype(np.float64) - own[sl, 2].astype(np.float64)
    obs[sl, 1] = np.where(obs[sl, 2] != 0, np.mod(np.arctan2(dx, dy) + sigma * z, 2 * np.pi), 0.0)
    return replace(p, own=own, obs=obs, meta=m, rows=d + leg_rows)


def _engagement_turns(m: dict[str, Any]) -> list[tuple[int, int]]:
    if isinstance(m.get("ownship_turns"), list):
        return [(int(a), int(b)) for a, b in m["ownship_turns"]]
    out = []
    for a, b in (
        (m.get("turn_start_index"), m.get("zig_index")),
        (m.get("turn2_start_index"), m.get("zig2_index")),
    ):
        if a is not None and b is not None and int(a) >= 0 and int(b) >= 0:
            out.append((int(a), int(b)))
    return out


def _bearings(tx: np.ndarray, ty: np.ndarray, ox: np.ndarray, oy: np.ndarray) -> np.ndarray:
    out: np.ndarray = np.arctan2(tx - ox, ty - oy)
    return out


def _wrap(a: np.ndarray) -> np.ndarray:
    out: np.ndarray = (a + np.pi) % (2 * np.pi) - np.pi
    return out


def leg_scores(
    p: Period,
    d: int,
    states: list[np.ndarray],
    weights: np.ndarray,
    legs: list[Leg],
    leg_rows: int,
) -> dict[str, dict[str, float]]:
    """Per menu leg: the weighted discrimination between the candidates' predicted bearings
    (``between``), between the declared track (``states[0]``) and its range ghosts (``ghost``),
    and their sum (``score``), in units of χ². ``states``: each candidate's [d, 4] (x, y, vx, vy)
    over the history in the period's rows; ``weights`` their probabilities."""
    k = p.first + d - 1
    rate = float(p.meta["parameters"]["ownship_turn_rate_rad_s"])
    sigma = float(p.meta["parameters"]["noise_sigma_rad"])
    x0, y0, c0, v = (float(p.own[k, j]) for j in (1, 2, 3, 4))
    ov = np.array([v * math.sin(c0), v * math.cos(c0)])
    tau = (np.arange(leg_rows) + 1) * p.dt
    last = [np.asarray(s[d - 1], dtype=np.float64) for s in states]
    out = {}
    for leg in legs:
        own = ownship_leg(x0, y0, c0, v, rate, leg.delta or 0.0, p.dt, leg_rows)
        ox, oy = own[:, 1], own[:, 2]
        preds = [_bearings(s[0] + s[2] * tau, s[1] + s[3] * tau, ox, oy) for s in last]
        between = 0.0
        for i in range(len(preds)):
            for j in range(i + 1, len(preds)):
                dd = _wrap(preds[i] - preds[j]) / sigma
                between += float(weights[i] * weights[j] * np.sum(dd * dd))
        s0 = last[0]
        ghost = 0.0
        for lam in GHOSTS:
            gx0 = x0 + lam * (s0[0] - x0)
            gy0 = y0 + lam * (s0[1] - y0)
            gv = lam * s0[2:4] + (1 - lam) * ov
            g = _bearings(gx0 + gv[0] * tau, gy0 + gv[1] * tau, ox, oy)
            dd = _wrap(g - preds[0]) / sigma
            ghost += float(np.sum(dd * dd)) / len(GHOSTS)
        out[leg.name] = {"between": between, "ghost": ghost, "score": between + ghost}
    return out


def lead_lag(p: Period, d: int, state: np.ndarray) -> Leg:
    """The fixed rule: a turn of ``LEAD_LAG_DEG`` to the side that leaves the ownship's velocity
    across the line of sight most opposite to the target's (estimated by the declared track at
    the decision), so the ownship crosses behind the target."""
    k = p.first + d - 1
    x0, y0, c0, v = (float(p.own[k, j]) for j in (1, 2, 3, 4))
    s = np.asarray(state[d - 1], dtype=np.float64)
    los = np.array([s[0] - x0, s[1] - y0])
    los /= max(float(np.hypot(*los)), 1e-9)
    across = np.array([los[1], -los[0]])
    ut = float(across @ s[2:4])
    best: tuple[float, Leg] | None = None
    for sign in (-1.0, 1.0):
        c1 = c0 + sign * math.radians(LEAD_LAG_DEG)
        uo = float(across @ np.array([v * math.sin(c1), v * math.cos(c1)]))
        key = uo * math.copysign(1.0, ut) if ut != 0 else uo
        if best is None or key < best[0]:
            best = (
                key,
                Leg(f"turn{int(sign * LEAD_LAG_DEG):+d}", sign * math.radians(LEAD_LAG_DEG)),
            )
    assert best is not None
    return best[1]


def random_leg(p: Period) -> Leg:
    """A menu turn drawn from the engagement's own stream (the same for a given engagement)."""
    s = int(mix64(np.uint64(parse_seed(str(p.meta["seed"]))) ^ POLICY_STREAM))
    legs = menu(hold=False)
    return legs[int(np.random.default_rng(s).integers(len(legs)))]
