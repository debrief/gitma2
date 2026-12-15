# ruff: noqa
"""Bayes headroom on real tracks (development, spent seed 382 validation periods).

MAP track under a nearly-constant-velocity (white acceleration, intensity q) prior, by the
iterated extended RTS smoother (Gauss-Newton), on the period's bearings (noisy, or noise-free).
Started from the true track (and from it scaled in range), so search failure is excluded: the
error is what this prior and these bearings allow near the truth.

Usage: bayes.py KIND START STOP Q1,Q2,...   (q in m^2/s^3)
"""

import json
import sys

import numpy as np

sys.path.insert(0, "scripts/research")
pass
from ctlx_dev import build  # noqa: E402

from tma2.timelate.score import row_errors, truth_rows  # noqa: E402

SIG = np.deg2rad(1.0)


def ieks(t, ox, oy, z, v, x_init, q, iters=30):
    n = t.size
    xs = x_init.copy()
    for _ in range(iters):
        # forward KF with bearings linearised at xs
        m = np.zeros((n, 4))
        P = np.zeros((n, 4, 4))
        mp = np.zeros((n, 4))
        Pp = np.zeros((n, 4, 4))
        for k in range(n):
            if k == 0:
                mk, Pk = xs[0].copy(), np.diag([1e8, 1e8, 1e2, 1e2])
            else:
                dt = t[k] - t[k - 1]
                F = np.array([[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1.0]])
                Q = q * np.array(
                    [
                        [dt**3 / 3, 0, dt**2 / 2, 0],
                        [0, dt**3 / 3, 0, dt**2 / 2],
                        [dt**2 / 2, 0, dt, 0],
                        [0, dt**2 / 2, 0, dt],
                    ]
                )
                mk = F @ m[k - 1]
                Pk = F @ P[k - 1] @ F.T + Q
            mp[k], Pp[k] = mk, Pk
            if v[k]:
                dx, dy = xs[k, 0] - ox[k], xs[k, 1] - oy[k]
                r2 = dx * dx + dy * dy
                H = np.array([dy / r2, -dx / r2, 0, 0])
                h0 = np.arctan2(dx, dy)
                innov = ((z[k] - h0 + np.pi) % (2 * np.pi) - np.pi) - H @ (mk - xs[k])
                S = H @ Pk @ H + SIG**2
                K = Pk @ H / S
                mk = mk + K * innov
                Pk = Pk - np.outer(K, H @ Pk)
            m[k], P[k] = mk, Pk
        # RTS
        ms = m.copy()
        for k in range(n - 2, -1, -1):
            dt = t[k + 1] - t[k]
            F = np.array([[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1.0]])
            G = P[k] @ F.T @ np.linalg.inv(Pp[k + 1])
            ms[k] = m[k] + G @ (ms[k + 1] - mp[k + 1])
        step = float(np.abs(ms[:, :2] - xs[:, :2]).max())
        xs = ms
        if step < 0.5:
            break
    return xs


def main():
    kind, a0, a1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    qs = [float(u) for u in sys.argv[4].split(",")]
    out = []
    for o in range(a0, a1):
        ps = build(kind, o, 1)
        if not ps or ps[0].ordinal != o:
            continue
        x = ps[0]
        a, b = x.first, x.first + x.rows
        t = x.own[a:b, 0].astype(float) - float(x.own[a, 0])
        ox, oy = x.own[a:b, 1].astype(float), x.own[a:b, 2].astype(float)
        z, v = x.obs[a:b, 1].astype(float), x.obs[a:b, 2] != 0
        tr = truth_rows(x)
        truth = np.stack(
            [tr[:, 0], tr[:, 1], tr[:, 3] * np.sin(tr[:, 2]), tr[:, 3] * np.cos(tr[:, 2])], axis=1
        )
        pick = np.arange(0, x.rows, 6)
        rec = {"ordinal": o, "kind": kind}
        for q in qs:
            for lab, sc in (("t", 1.0), ("t1.2", 1.2), ("t0.8", 0.8)):
                init = truth.copy()
                init[:, 0] = ox + (truth[:, 0] - ox) * sc
                init[:, 1] = oy + (truth[:, 1] - oy) * sc
                init[:, 2:] = truth[:, 2:] * sc
                xs = ieks(t, ox, oy, z, v, init, q)
                e = row_errors(xs, tr)[pick, :3]
                rec[f"q{q:g}-{lab}"] = [float(np.nanmedian(e[:, j])) for j in range(3)]
        print(json.dumps(rec), flush=True)
        out.append(rec)
    with open(f"/tmp/rep/bayes_{kind}_{a0}.json", "w") as f:
        json.dump(out, f)


if __name__ == "__main__":
    main()
