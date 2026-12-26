"""The time-late control's arc model and bearing residuals, compiled (research note 21).

``patch()`` replaces ``arc.arc_states``, ``retest.arc_states`` and ``retest._resid`` in this
process with numba versions of the same arithmetic. Development scripts only: the package's
NumPy code stays the documentation of record.
"""

from __future__ import annotations

import numpy as np
from numba import njit

from tma2.timelate import arc, retest

SUB, MIN_SPEED = arc.SUB, arc.MIN_SPEED


@njit(cache=True)
def _course_speed(theta, spans, t):  # type: ignore[no-untyped-def]
    c, s = theta[2], theta[3]
    for j in range(spans.shape[0]):
        r = min(max((t - spans[j, 0]) / (spans[j, 1] - spans[j, 0]), 0.0), 1.0)
        c += r * theta[4 + 2 * j]
        s += r * theta[5 + 2 * j]
    return c, max(s, MIN_SPEED)


@njit(cache=True)
def _states(theta, times, spans):  # type: ignore[no-untyped-def]
    n = times.shape[0]
    out = np.empty((n, 4))
    px = py = 0.0
    for i in range(n):
        t = times[i]
        c, s = _course_speed(theta, spans, t)
        out[i, 0], out[i, 1] = theta[0] + px, theta[1] + py
        out[i, 2], out[i, 3] = s * np.sin(c), s * np.cos(c)
        if i + 1 == n:
            break
        h = times[i + 1] - t
        turning = False
        for j in range(spans.shape[0]):
            turning = turning or (spans[j, 0] < times[i + 1] and spans[j, 1] > t)
        if not turning:  # constant velocity: the midpoint sum is exact
            px += out[i, 2] * h
            py += out[i, 3] * h
            continue
        for k in range(SUB):
            c, s = _course_speed(theta, spans, t + h * (k + 0.5) / SUB)
            px += s * np.sin(c) * h / SUB
            py += s * np.cos(c) * h / SUB
    return out


@njit(cache=True)
def _residuals(theta, times, spans, ox, oy, z, valid, sigma):  # type: ignore[no-untyped-def]
    st = _states(theta, times, spans)
    out = np.empty(times.shape[0])
    k = 0
    for i in range(times.shape[0]):
        if valid[i]:
            d = z[i] - np.arctan2(st[i, 0] - ox[i], st[i, 1] - oy[i])
            out[k] = ((d + np.pi) % (2 * np.pi) - np.pi) / sigma
            k += 1
    return out[:k]


def _f(a: np.ndarray) -> np.ndarray:
    return np.ascontiguousarray(a, dtype=np.float64)


def arc_states(theta: np.ndarray, times: np.ndarray, spans: np.ndarray) -> np.ndarray:
    out: np.ndarray = _states(_f(theta), _f(times), _f(spans).reshape(-1, 2))
    return out


def resid(pb: retest.Problem, theta: np.ndarray, spans: np.ndarray) -> np.ndarray:
    t, ox, oy, z, v, sigma = pb
    out: np.ndarray = _residuals(
        _f(theta), _f(t), _f(spans).reshape(-1, 2), _f(ox), _f(oy), _f(z), v.astype(np.bool_),
        float(sigma),
    )  # fmt: skip
    return out


def patch() -> None:
    arc.arc_states = arc_states
    retest.arc_states = arc_states
    retest._resid = resid
