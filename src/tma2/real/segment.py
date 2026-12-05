"""A manoeuvre table derived from a track alone (spec 049, task T008).

A manoeuvre is a maximal run of rows where the course rate exceeds ``rate_rad_s`` or the
acceleration exceeds ``acc_mps2``, lasting at least ``min_s``, after merging runs separated by
less than ``merge_s``, and changing course by at least ``min_angle_rad`` or speed by at least
``min_dv_mps``. Its kind is ``course``, ``speed`` or ``both``. Output rows are in the period's
``meta["manoeuvres"]`` form so ``Period.spans()`` and the matching read it unchanged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class SegSettings:
    rate_rad_s: float = np.radians(0.15)  # with acc_mps2, chosen by FR-003 (T007)
    acc_mps2: float = 0.01
    min_s: float = 30.0
    merge_s: float = 60.0
    min_angle_rad: float = np.radians(10.0)
    min_dv_mps: float = 0.5
    smooth_s: float = 30.0  # moving average of the rates before thresholding


def _wrap(a: np.ndarray) -> np.ndarray:
    out: np.ndarray = (a + np.pi) % (2 * np.pi) - np.pi
    return out


def _ma(v: np.ndarray, k: int) -> np.ndarray:
    if k <= 1:
        return v
    w = np.ones(k) / k
    out: np.ndarray = np.convolve(np.pad(v, (k // 2, k - 1 - k // 2), mode="edge"), w, "valid")
    return out


def derive(tgt: np.ndarray, s: SegSettings | None = None) -> list[dict[str, Any]]:
    """Manoeuvres of a [S, 5] track (t, x, y, course, speed) as row-index spans."""
    s = s or SegSettings()
    dt = float(tgt[1, 0] - tgt[0, 0])
    c, v = tgt[:, 3], tgt[:, 4]
    k = max(1, int(round(s.smooth_s / dt)))
    rate = _ma(np.gradient(np.unwrap(c), dt), k)
    acc = _ma(np.gradient(v, dt), k)
    hot_c = np.abs(rate) > s.rate_rad_s
    hot_v = np.abs(acc) > s.acc_mps2
    hot = hot_c | hot_v
    spans: list[list[int]] = []
    i, n = 0, len(hot)
    while i < n:
        if not hot[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and hot[j + 1]:
            j += 1
        if spans and (i - spans[-1][1]) * dt < s.merge_s:
            spans[-1][1] = j
        else:
            spans.append([i, j])
        i = j + 1
    out = []
    cu = np.unwrap(c)
    for a, b in spans:
        if (b - a) * dt < s.min_s:
            continue
        dc = abs(float(cu[b] - cu[a]))
        dv = abs(float(v[b] - v[a]))
        is_c, is_v = dc >= s.min_angle_rad, dv >= s.min_dv_mps
        if not (is_c or is_v):
            continue
        kind = "both" if is_c and is_v else ("course" if is_c else "speed")
        out.append(
            {
                "kind": kind,
                "start_index": int(a),
                "end_index": int(b),
                "start_time_s": float(tgt[a, 0]),
                "course_change_rad": float(cu[b] - cu[a]),
                "speed_change_mps": float(v[b] - v[a]),
            }
        )
    return out
