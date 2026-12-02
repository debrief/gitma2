"""Shared helpers for the ghost studies (research note 16, follow-on A; development work on
spent seeds, nothing registered).

A *ghost* of a target T seen from ownship O is G = O + λ (T − O): the same bearings at λ
times the range. Its velocity is (1 − λ) v_O + λ v_T, so it carries the target's manoeuvres
scaled by λ and one more at every ownship turn.

``periods`` cuts periods as ``tma2.timelate.periods`` does; it is repeated here only so that
these scripts run where torch is not installed (the package's module imports the scorer).
"""

from __future__ import annotations

import contextlib
import math
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import numpy as np

from tma2.data.f32pack import iter_pack_raw
from tma2.sim.prng import create_rng, mix64, parse_seed, uniform_int
from tma2.timelate import prior as prior_mod
from tma2.timelate.arc import arc_states
from tma2.timelate.retest import Problem

CUT_STREAM = np.uint64(0x7D3A_91C4_55E0_13B7)
MIN_SECONDS = 1200.0


@dataclass
class P:
    ordinal: int
    meta: dict[str, Any]
    t: np.ndarray  # [rows] s from the period's start
    own: np.ndarray  # [rows, 4] x, y, vx, vy
    tgt: np.ndarray  # [rows, 4]
    z: np.ndarray
    valid: np.ndarray
    sigma: float
    spans: np.ndarray  # [M, 2] true manoeuvres, s (run4's convention)
    kinds: np.ndarray  # [M, 2]
    own_turns: np.ndarray  # [K, 2] s

    @property
    def pb(self) -> Problem:
        return (self.t, self.own[:, 0], self.own[:, 1], self.z, self.valid, self.sigma)


def _cut(seed: np.uint64, samples: int, dt: float) -> tuple[int, int]:
    lo = int(round(MIN_SECONDS / dt))
    if samples <= lo:
        return 0, samples
    s = create_rng(np.uint64(mix64(np.uint64(seed) ^ CUT_STREAM)))
    rows = lo + uniform_int(s, samples - lo + 1)
    first = uniform_int(s, samples - rows + 1)
    return int(first), int(rows)


def _xyv(a: np.ndarray) -> np.ndarray:
    """Pack rows (t, x, y, course, speed) to [rows, 4] x, y, vx, vy."""
    c, s = a[:, 3].astype(np.float64), a[:, 4].astype(np.float64)
    return np.stack([a[:, 1], a[:, 2], s * np.sin(c), s * np.cos(c)], axis=1).astype(np.float64)


def periods(path: str, start: int, count: int) -> Iterator[P]:
    j = 0
    for _, m, own, tgt, obs in iter_pack_raw(path):
        if abs(float(m["parameters"]["noise_sigma_rad"]) - math.pi / 180) > 1e-6:
            continue
        if j >= start + count:
            return
        if j >= start:
            n = int(own.shape[0])
            dt = float(m["parameters"]["dt_s"])
            first, rows = _cut(parse_seed(str(m["seed"])), n, dt)
            a, b = first, first + rows
            last = b - 1
            t = own[a:b, 0].astype(np.float64) - float(own[a, 0])
            sp, kd = [], []
            for s in m.get("manoeuvres") or []:
                p, q = int(s["start_index"]), int(s["end_index"])
                if q < first or p > last:
                    continue
                p, q = max(p, first) - first, min(q, last) - first
                if q > p:
                    sp.append([t[max(p - 1, 0)], t[q]])
                    kd.append([s["kind"] in ("course", "both"), s["kind"] in ("speed", "both")])
            turns = []
            for ka, kb in (("turn_start_index", "zig_index"), ("turn2_start_index", "zig2_index")):
                p, q = m.get(ka), m.get(kb)
                if p is None or q is None or int(p) < 0 or int(q) < 0:
                    continue
                p, q = int(p), int(q)
                if q < first or p > last:
                    continue
                turns.append([t[max(max(p, first) - first - 1, 0)], t[min(q, last) - first]])
            yield P(
                j,
                m,
                t,
                _xyv(own[a:b]),
                _xyv(tgt[a:b]),
                obs[a:b, 1].astype(np.float64),
                obs[a:b, 2] != 0,
                float(m["parameters"]["noise_sigma_rad"]),
                np.array(sp, dtype=np.float64).reshape(-1, 2),
                np.array(kd, dtype=bool).reshape(-1, 2),
                np.array(turns, dtype=np.float64).reshape(-1, 2),
            )
        j += 1


def ghost(own: np.ndarray, tgt: np.ndarray, lam: float) -> np.ndarray:
    """[rows, 4] the ghost's states."""
    return own + lam * (tgt - own)


def merged(spans: np.ndarray, extra: np.ndarray, t_end: float) -> np.ndarray:
    """The union of two span lists, overlapping or touching spans merged, kept inside the
    solver's limits (duration 10 to 900 s, inside the period)."""
    both = sorted([list(s) for s in spans] + [list(s) for s in extra])
    out: list[list[float]] = []
    for a, b in both:
        a, b = max(a, 0.0), min(b, t_end)
        if b - a < 10.0:
            b = min(a + 10.0, t_end)
            a = b - 10.0
        if out and a <= out[-1][1] + 1.0:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    for s in out:
        s[1] = min(s[1], s[0] + 900.0)
    return np.array(out, dtype=np.float64).reshape(-1, 2)


@contextlib.contextmanager
def range_pinned(pb: Problem, mean_range: float, rel_sd: float = 0.002) -> Iterator[None]:
    """Within this block every posterior fit carries one more residual that holds the track's
    range, averaged over the period's rows, at ``mean_range`` (sd ``rel_sd`` of it). The
    evidence functions are not changed: read the bearings' cost and the prior's parts of a
    pinned fit, not its Occam factor."""
    t, ox, oy = pb[0], pb[1], pb[2]
    orig = prior_mod.prior_residuals

    def pinned(p: Any, theta: np.ndarray, spans: np.ndarray, kinds: np.ndarray) -> np.ndarray:
        st = arc_states(theta, t, spans)
        r = float(np.hypot(st[:, 0] - ox, st[:, 1] - oy).mean())
        return np.concatenate(
            [orig(p, theta, spans, kinds), [(r - mean_range) / (rel_sd * mean_range)]]
        )

    prior_mod.prior_residuals = pinned  # type: ignore[assignment]
    try:
        yield
    finally:
        prior_mod.prior_residuals = orig  # type: ignore[assignment]


def range_errors(states: np.ndarray, p: P) -> np.ndarray:
    """Per-row log of estimated range over true range."""
    re = np.hypot(states[:, 0] - p.own[:, 0], states[:, 1] - p.own[:, 1])
    rt = np.hypot(p.tgt[:, 0] - p.own[:, 0], p.tgt[:, 1] - p.own[:, 1])
    out: np.ndarray = np.log(re / rt)
    return out
