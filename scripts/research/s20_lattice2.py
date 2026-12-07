"""Note 20, design B kill test, second form: positions on the window-fitted bearing at each
range bin, a second-order dynamic programme on acceleration (truncated quadratic), then a
continuous coordinate polish. Used by /tmp-style driver in experiments/20261206-s20-killtests."""

import numpy as np
import s20_lattice as L  # noqa: I001, N812


def pos_of(ox, oy, R, th):
    return ox + R * np.sin(th), oy + R * np.cos(th)


def track2(p, half_rows=120, every=24, sa=0.004, cap=8.0, uw=None, nb=128, sweeps=4):
    a, b = p.first, p.first + p.rows
    t = p.obs[a:b, 0].astype(float)
    z = p.obs[a:b, 1].astype(float)
    v = p.obs[a:b, 2] != 0
    ox, oy = p.own[a:b, 1].astype(float), p.own[a:b, 2].astype(float)
    sig = float(p.meta["parameters"]["noise_sigma_rad"])
    an = np.arange(0, p.rows, every)
    if an[-1] != p.rows - 1:
        an = np.append(an, p.rows - 1)
    Rsave = L.R
    L.R = np.exp(np.linspace(np.log(800.0), np.log(80000.0), nb))
    c, pos, _ = L.nodes(t, z, v, ox, oy, an, half_rows, sig)
    R = L.R
    L.R = Rsave
    th = np.arctan2(pos[..., 0] - ox[an, None], pos[..., 1] - oy[an, None])
    n = len(an)
    dt = np.diff(t[an])
    w = uw if uw is not None else every
    u = w * c
    X, Y = pos[..., 0], pos[..., 1]

    def pen(i, J0, J1, J2):  # acceleration at anchor i between i-1,i,i+1 (broadcast index arrays)
        d0, d1 = dt[i - 1], dt[i]
        ax = ((X[i + 1][J2] - X[i][J1]) / d1 - (X[i][J1] - X[i - 1][J0]) / d0) / (0.5 * (d0 + d1))
        ay = ((Y[i + 1][J2] - Y[i][J1]) / d1 - (Y[i][J1] - Y[i - 1][J0]) / d0) / (0.5 * (d0 + d1))
        return np.minimum((ax * ax + ay * ay) / (2 * sa * sa), cap)

    J = np.arange(nb)
    f = u[0][:, None] + u[1][None, :]  # [j0, j1]
    back = []
    for i in range(1, n - 1):
        P = pen(i, J[:, None, None], J[None, :, None], J[None, None, :])  # [j0,j1,j2]
        tot = f[:, :, None] + P
        arg = tot.argmin(0)  # [j1,j2]
        f = tot.min(0) + u[i + 1][None, :]
        back.append(arg)
    j1, j2 = np.unravel_index(np.argmin(f), f.shape)
    path = [j2, j1]
    for arg in reversed(back):
        j0 = arg[path[-1], path[-2]]
        path.append(j0)
    path = np.array(path[::-1])
    lr = np.log(R)[path].astype(float)
    # continuous polish: coordinate search on log r with linear interp of unary and theta
    gl = np.log(R)

    def at(i, x):
        k = np.interp(x, gl, np.arange(nb))
        uu = np.interp(k, np.arange(nb), u[i])
        tt = np.interp(k, np.arange(nb), np.unwrap(th[i]))
        r = np.exp(x)
        return uu, ox[an[i]] + r * np.sin(tt), oy[an[i]] + r * np.cos(tt)

    step = gl[1] - gl[0]
    for _ in range(sweeps):
        for i in range(n):
            cand = lr[i] + np.linspace(-1.5, 1.5, 31) * step
            best, bc = lr[i], np.inf
            for x in cand:
                uu, px, py = at(i, x)
                tot = uu
                for k in (i - 1, i, i + 1):
                    if 1 <= k <= n - 2:
                        pts = []
                        for m in (k - 1, k, k + 1):
                            pts.append(at(m, x if m == i else lr[m])[1:])
                        d0, d1 = dt[k - 1], dt[k]
                        ax = ((pts[2][0] - pts[1][0]) / d1 - (pts[1][0] - pts[0][0]) / d0) / (
                            0.5 * (d0 + d1)
                        )
                        ay = ((pts[2][1] - pts[1][1]) / d1 - (pts[1][1] - pts[0][1]) / d0) / (
                            0.5 * (d0 + d1)
                        )
                        tot += min((ax * ax + ay * ay) / (2 * sa * sa), cap)
                if tot < bc:
                    bc, best = tot, x
            lr[i] = best
    P = np.array([at(i, lr[i])[1:] for i in range(n)])
    tm = t[an]
    vx = np.gradient(P[:, 0], tm)
    vy = np.gradient(P[:, 1], tm)
    rows = np.arange(p.rows)
    return np.stack([np.interp(rows, an, q) for q in (P[:, 0], P[:, 1], vx, vy)], 1)
