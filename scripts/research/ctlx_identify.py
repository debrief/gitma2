# ruff: noqa
"""Representation / identifiability check on noise-free real bearings (development, spent seed 382)."""

import json
import sys

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, "scripts/research")
pass
from ctlx_dev import build

from tma2.timelate.cwander import _cumint, bspline_basis
from tma2.timelate.score import truth_rows


def track(p, t, B):
    k = B.shape[1]
    c = B @ p[2 : 2 + k]
    s = np.exp(B @ p[2 + k :])
    vx, vy = s * np.sin(c), s * np.cos(c)
    return p[0] + _cumint(t, vx), p[1] + _cumint(t, vy), vx, vy


out = []
for o in range(int(sys.argv[1]), int(sys.argv[2])):
    x = build("realnf", o, 1)[0]
    a, b = x.first, x.first + x.rows
    t = x.own[a:b, 0].astype(float) - float(x.own[a, 0])
    ox, oy = x.own[a:b, 1].astype(float), x.own[a:b, 2].astype(float)
    z = x.obs[a:b, 1].astype(float)
    v = x.obs[a:b, 2] != 0
    tr = truth_rows(x)
    rng = np.hypot(tr[:, 0] - ox, tr[:, 1] - oy)
    rec = {"ordinal": o}
    for knot in (1800.0, 600.0, 300.0):
        B = bspline_basis(t, knot)
        k = B.shape[1]
        # unwrap true course
        c_true = np.unwrap(np.arctan2(np.gradient(tr[:, 0], t), np.gradient(tr[:, 1], t)))
        sp = np.maximum(np.hypot(np.gradient(tr[:, 0], t), np.gradient(tr[:, 1], t)), 0.2)
        p0 = np.concatenate(
            [
                [tr[0, 0], tr[0, 1]],
                np.linalg.lstsq(B, c_true, rcond=None)[0],
                np.linalg.lstsq(B, np.log(sp), rcond=None)[0],
            ]
        )
        fpos = lambda p: np.concatenate(
            [track(p, t, B)[0] - tr[:, 0], track(p, t, B)[1] - tr[:, 1]]
        )
        pp = least_squares(fpos, p0, max_nfev=200).x
        X, Y, _, _ = track(pp, t, B)
        rep_pos = float(np.median(np.hypot(X - tr[:, 0], Y - tr[:, 1])))
        rep_rng = float(np.median(np.abs(np.hypot(X - ox, Y - oy) - rng) / rng))

        def fb(p):
            X, Y, _, _ = track(p, t, B)
            bb = np.arctan2(X - ox, Y - oy)
            return (((z - bb + np.pi) % (2 * np.pi) - np.pi)[v]) / np.deg2rad(1.0)

        res = {}
        for lab, scale in (("truth", 1.0), ("x1.2", 1.2), ("x0.8", 0.8)):
            q = pp.copy()
            # scale range about ownship start: move start position and speed
            q[0] = ox[0] + (pp[0] - ox[0]) * scale
            q[1] = oy[0] + (pp[1] - oy[0]) * scale
            q[2 + k :] = pp[2 + k :] + np.log(scale)
            f = least_squares(fb, q, max_nfev=300)
            X, Y, _, _ = track(f.x, t, B)
            e = float(np.median(np.abs(np.hypot(X - ox, Y - oy) - rng) / rng))
            res[lab] = (round(e, 4), round(float(2 * f.cost), 2))
        rec[str(int(knot))] = {
            "rep_pos_m": round(rep_pos, 1),
            "rep_range": round(rep_rng, 5),
            "fit": res,
        }
        print(o, int(knot), rec[str(int(knot))], flush=True)
    out.append(rec)
json.dump(out, open(f"/tmp/rep/rep_{sys.argv[1]}.json", "w"))
