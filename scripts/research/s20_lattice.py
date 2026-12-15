"""Note 20, design B kill test (free, CPU): is a time x log-range lattice precise enough?

No learning. For each anchor (every 60 s) and each range bin, a constant-velocity fit to the
bearings in a window around the anchor with the target held at that range at the anchor
(three unknowns: the bearing at the anchor and the velocity; Gauss-Newton, vectorised over
bins). Nodes carry the fit's cost, position and velocity. A min-sum dynamic programme over
the bins, with hand-set costs for position inconsistency and velocity change between
anchors, picks one range per anchor; sub-bin by a parabola on the min-marginals. The track
is read against the stored control (`ctl-d1-q0.01`) on spent seed 341 (spec 016's record).

Kill line (note 20): control / lattice in range at least 1 / 1.2 on the tight third.

    PYTHONPATH=src python scripts/research/s20_lattice.py --record <dir> --data <dir> \
        --split man2 --periods 60 --out experiments/<id>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import rf_stage1 as rf  # noqa: E402

from tma2.timelate.periods import iter_periods  # noqa: E402
from tma2.timelate.score import row_errors, truth_rows  # noqa: E402

R = np.exp(np.linspace(np.log(800.0), np.log(80_000.0), 160))


def wrap(a: np.ndarray) -> np.ndarray:
    return (a + np.pi) % (2 * np.pi) - np.pi


def nodes(t, z, v, ox, oy, anchors, half, sigma, iters=3):
    """Per anchor and bin: cost (mean squared normalised residual), position (2), velocity (2).

    The bearing at the anchor is a local quadratic fit to the bearings (the same for every bin);
    the velocity is the weighted pseudo-linear least-squares fit given the position at that
    range (re-weighted by the fitted ranges), with a weak ridge (15 m/s)."""
    na, nb = len(anchors), len(R)
    cost = np.full((na, nb), np.inf)
    pos = np.zeros((na, nb, 2))
    vel = np.zeros((na, nb, 2))
    for i, k in enumerate(anchors):
        lo, hi = max(0, k - half), min(len(t), k + half + 1)
        w = v[lo:hi]
        if w.sum() < 6:
            continue
        tt, zz = t[lo:hi][w] - t[k], z[lo:hi][w]
        ox_, oy_ = ox[lo:hi][w], oy[lo:hi][w]
        near = np.abs(tt) <= 300.0
        if near.sum() < 4:
            near = np.argsort(np.abs(tt))[:8]
        zu = np.unwrap(zz)
        cq = np.polyfit(tt[near], zu[near], 2 if np.sum(near) > 8 else 1)
        th = float(np.polyval(cq, 0.0))
        px, py = ox[k] + R * np.sin(th), oy[k] + R * np.cos(th)
        nx, ny = np.cos(zz), -np.sin(zz)  # normal to each measured bearing
        # residual distance n . (p0 + v tau - o) = 0 -> linear in v
        base = nx[None] * (px[:, None] - ox_[None]) + ny[None] * (py[:, None] - oy_[None])
        ax_, ay_ = nx * tt, ny * tt
        rr = np.broadcast_to(R[:, None], base.shape).copy()
        vx = np.zeros(nb)
        vy = np.zeros(nb)
        for _ in range(iters):
            wt = 1.0 / (np.maximum(rr, 100.0) ** 2 * sigma**2)
            a11 = (wt * ax_ * ax_).sum(1) + 1 / 15.0**2
            a12 = (wt * ax_ * ay_).sum(1)
            a22 = (wt * ay_ * ay_).sum(1) + 1 / 15.0**2
            b1 = -(wt * ax_ * base).sum(1)
            b2 = -(wt * ay_ * base).sum(1)
            det = a11 * a22 - a12 * a12
            vx = (a22 * b1 - a12 * b2) / det
            vy = (a11 * b2 - a12 * b1) / det
            X = px[:, None] + vx[:, None] * tt[None] - ox_[None]
            Y = py[:, None] + vy[:, None] * tt[None] - oy_[None]
            rr = np.hypot(X, Y)
        # then damped Gauss-Newton on (bearing at the anchor, velocity), ridge on velocity
        thv = np.full(nb, th)
        lam = np.full(nb, 1e-2)

        def resid(thv, vx, vy):
            px_, py_ = ox[k] + R * np.sin(thv), oy[k] + R * np.cos(thv)  # noqa: B023
            X = px_[:, None] + vx[:, None] * tt[None] - ox_[None]  # noqa: B023
            Y = py_[:, None] + vy[:, None] * tt[None] - oy_[None]  # noqa: B023
            return X, Y, wrap(zz[None] - np.arctan2(X, Y)) / sigma  # noqa: B023

        def total(res, vx, vy):
            return (res**2).sum(1) + (vx**2 + vy**2) / 15.0**2

        X, Y, res = resid(thv, vx, vy)
        cur = total(res, vx, vy)
        for _ in range(8):
            d2 = X * X + Y * Y
            gx, gy = Y / d2 / sigma, -X / d2 / sigma  # d(model bearing)/d(X,Y) / sigma
            J = np.stack([gx * (R * np.cos(thv))[:, None] - gy * (R * np.sin(thv))[:, None],
                          gx * tt[None], gy * tt[None]], axis=2)  # fmt: skip
            A = np.einsum("bni,bnj->bij", J, J)
            A[:, 1, 1] += 1 / 15.0**2
            A[:, 2, 2] += 1 / 15.0**2
            g = np.einsum("bni,bn->bi", J, res)
            g[:, 1] -= vx / 15.0**2
            g[:, 2] -= vy / 15.0**2
            D = A + lam[:, None, None] * np.eye(3) * np.diagonal(A, axis1=1, axis2=2)[:, :, None]
            st = np.linalg.solve(D, g[..., None])[..., 0]
            nt, nvx, nvy = thv + st[:, 0], vx + st[:, 1], vy + st[:, 2]
            nX, nY, nres = resid(nt, nvx, nvy)
            new = total(nres, nvx, nvy)
            ok = new < cur
            thv = np.where(ok, nt, thv)
            vx, vy = np.where(ok, nvx, vx), np.where(ok, nvy, vy)
            X, Y, res = np.where(ok[:, None], nX, X), np.where(ok[:, None], nY, Y), np.where(
                ok[:, None], nres, res)  # fmt: skip
            cur = np.where(ok, new, cur)
            lam = np.where(ok, lam / 3, lam * 5)
        px, py = ox[k] + R * np.sin(thv), oy[k] + R * np.cos(thv)
        cost[i] = (res**2).sum(1) / w.sum()
        pos[i] = np.stack([px, py], 1)
        vel[i] = np.stack([vx, vy], 1)
    bad = ~np.isfinite(cost) | (np.hypot(vel[..., 0], vel[..., 1]) > 20.0)
    cost[bad] = 1e3
    return cost, pos, vel


def dp(cost, pos, vel, dt, unary_w, sp, sv, cap):
    """Min-sum over bins; returns min-marginals [na, nb]."""
    na, nb = cost.shape
    pair = []
    for i in range(na - 1):
        mid = 0.5 * (vel[i][:, None] + vel[i + 1][None])
        d = pos[i + 1][None] - pos[i][:, None] - mid * dt
        dv = vel[i + 1][None] - vel[i][:, None]
        c = (d**2).sum(-1) / (2 * sp**2) + np.minimum((dv**2).sum(-1) / (2 * sv**2), cap)
        pair.append(c)
    u = unary_w * cost
    f = np.zeros((na, nb))
    f[0] = u[0]
    for i in range(1, na):
        f[i] = u[i] + (f[i - 1][:, None] + pair[i - 1]).min(0)
    b = np.zeros((na, nb))
    for i in range(na - 2, -1, -1):
        b[i] = (pair[i] + (u[i + 1] + b[i + 1])[None]).min(1)
    return f + b


def subbin(m):
    j = np.argmin(m, axis=1)
    jj = np.clip(j, 1, m.shape[1] - 2)
    a, c, e = m[np.arange(len(m)), jj - 1], m[np.arange(len(m)), jj], m[np.arange(len(m)), jj + 1]
    den = a - 2 * c + e
    off = np.where(den > 0, 0.5 * (a - e) / np.where(den > 0, den, 1), 0.0)
    off = np.clip(off, -1, 1)
    return jj + off, j


def track(p, half_rows=120, every=12, sp=60.0, sv=0.15, cap=6.0, unary_w=None):
    a, b = p.first, p.first + p.rows
    t = p.obs[a:b, 0].astype(np.float64)
    z = p.obs[a:b, 1].astype(np.float64)
    v = p.obs[a:b, 2] != 0
    ox, oy = p.own[a:b, 1].astype(np.float64), p.own[a:b, 2].astype(np.float64)
    sigma = float(p.meta["parameters"]["noise_sigma_rad"])
    anchors = np.arange(0, p.rows, every)
    if anchors[-1] != p.rows - 1:
        anchors = np.append(anchors, p.rows - 1)
    cost, pos, vel = nodes(t, z, v, ox, oy, anchors, half_rows, sigma)
    dtv = np.diff(t[anchors])
    # unary weight: each bearing sits in about (2 * half / every) windows
    uw = unary_w if unary_w is not None else every / (2 * half_rows + 1) * (2 * half_rows + 1)
    m = np.zeros_like(cost)
    # dt varies only at the end; use per-step pair costs with the step's dt
    m = dp_var(cost, pos, vel, dtv, uw, sp, sv, cap)
    jf, j = subbin(m)
    lr = np.interp(jf, np.arange(len(R)), np.log(R))
    ix = np.arange(len(anchors))
    th = np.arctan2(pos[ix, j, 0] - ox[anchors], pos[ix, j, 1] - oy[anchors])
    rng = np.exp(lr)
    px, py = ox[anchors] + rng * np.sin(th), oy[anchors] + rng * np.cos(th)
    vx, vy = vel[ix, j, 0], vel[ix, j, 1]
    rows = np.arange(p.rows)
    st = np.stack([np.interp(rows, anchors, q) for q in (px, py, vx, vy)], 1)
    return st


def dp_var(cost, pos, vel, dtv, unary_w, sp, sv, cap):
    na, nb = cost.shape
    pair = []
    for i in range(na - 1):
        mid = 0.5 * (vel[i][:, None] + vel[i + 1][None])
        d = pos[i + 1][None] - pos[i][:, None] - mid * dtv[i]
        dv = vel[i + 1][None] - vel[i][:, None]
        pair.append((d**2).sum(-1) / (2 * sp**2) + np.minimum((dv**2).sum(-1) / (2 * sv**2), cap))
    u = unary_w * cost
    f = np.zeros((na, nb))
    f[0] = u[0]
    for i in range(1, na):
        f[i] = u[i] + (f[i - 1][:, None] + pair[i - 1]).min(0)
    b = np.zeros((na, nb))
    for i in range(na - 2, -1, -1):
        b[i] = (pair[i] + (u[i + 1] + b[i + 1])[None]).min(1)
    return f + b


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--split", default="man2")
    ap.add_argument("--periods", type=int, default=60)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--params", default="{}")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    kw = json.loads(a.params)
    z = np.load(Path(a.record) / f"{a.split}.errors.npz")
    period, bound = z["period"], z["bound"].astype(np.float64)
    det = np.isfinite(bound[:, 0]) & (bound[:, 0] < rf.UNDETERMINED)
    ps = list(iter_periods(str(rf.generate(a.split, Path(a.data))), 0, rf.SPLITS[a.split][1]))
    ps = ps[a.start : a.start + a.periods]
    keep = np.isin(period, [p.ordinal for p in ps])
    errs = []
    for p in ps:
        st = track(p, **kw)
        errs.append(row_errors(st, truth_rows(p))[:: rf.EVERY])
    e = np.full((len(period), 4), np.nan)
    e[keep] = np.concatenate(errs)
    d = det & keep
    res = {"params": kw, "periods": len(ps)}
    for name in ("ctl-d1-q0.01", "history-fixed", "learned-s1"):
        ref = z[f"err_{name}"].astype(np.float64)
        res[f"{name}/lattice"] = rf.reading(e, ref, period, bound, d)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.split}.json").write_text(json.dumps(res, indent=1) + "\n")
    for k, v in res.items():
        if isinstance(v, dict) and "control_over_model" in v:
            c = v["control_over_model"]
            th = " ".join(f"{x['ratio']:.2f}" for x in v["thirds"])
            print(
                f"{k}: {c['ratio']:.2f} [{c['lo']:.2f},{c['hi']:.2f}] med {c['median']:.2f} "
                f"thirds {th} course {v['control_over_model_course']['ratio']:.2f} "
                f"eff {v['efficiency']['range']:.2f} tight {v['efficiency']['range_tight']:.2f}"
            )


if __name__ == "__main__":
    main()
