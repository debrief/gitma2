"""Spec 040 E1: the cost of leaving one true target change out of the told-truth solve."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np

from tma2.headroom.estimators import RobustSettings
from tma2.headroom.gls import WhitenedLayer
from tma2.headroom.omit import cutoffs, omission_costs
from tma2.references.classical import bearing_data_from_arrays
from tma2.segment.score import iter_selected


def test_omission_costs(man2_pack: Path) -> None:
    for _j, m, own, _tgt, obs in iter_selected(man2_pack, 0, 8):
        d = bearing_data_from_arrays(m, own, obs)
        ms = m.get("manoeuvres") or []
        if len(ms) >= 2 and int(ms[1]["start_index"]) < d.n - 40:
            break
    c = cutoffs(m, d.n)
    assert c["all"] == [d.n - 1] and len(c["next"]) == len(ms)
    assert c["next"][0] == int(ms[1]["start_index"]) - 1 and c["next"][-1] == d.n - 1
    layer = WhitenedLayer(knots=12)
    mid = int(ms[1]["start_index"]) - 1  # the second change has not begun
    out = omission_costs(layer, d, m, [mid, d.n - 1], RobustSettings())
    early, late = out[mid], out[d.n - 1]
    assert early["plain"][0] is not None and early["plain"][1] is None
    assert len(late["plain"]) == len(ms) and len(late["white"]) == len(ms)
    assert all(v is not None and np.isfinite(v) for v in late["plain"])
    assert "plain_nf" not in late
    # causal in the cut-off: bearings after the row do not matter
    z = d.z.copy()
    z[mid + 1 :] += 0.2
    again = omission_costs(layer, replace(d, z=z), m, [mid], None)
    assert again[mid]["plain"] == early["plain"]
    # the truth's own noise-free bearings: an omitted change can only raise the cost
    # (a negative value would mean the full fit had not converged)
    tx, ty = _tgt_xy(man2_pack, d.index)
    z0 = np.arctan2(tx - d.ox, ty - d.oy)
    nf = omission_costs(layer, d, m, [d.n - 1], None, z0)[d.n - 1]["plain_nf"]
    assert all(v is not None and v > -1e-6 for v in nf)


def _tgt_xy(pack: Path, index: int) -> tuple[np.ndarray, np.ndarray]:
    for _j, m, _own, tgt, _obs in iter_selected(pack, 0, 8):
        if int(m["index"]) == index:
            return np.asarray(tgt[:, 0], float), np.asarray(tgt[:, 1], float)
    raise AssertionError(index)
