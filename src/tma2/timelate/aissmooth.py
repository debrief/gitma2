"""A classical control that knows how real ships move (overnight 2026-12-09, for the AIS test).

Real ships mostly run nearly straight and now and then manoeuvre. This control smooths a whole
period's bearings under exactly that prior and nothing learned:

- the target is nearly constant velocity with white acceleration whose intensity switches
  between ``q_quiet`` and ``q_man`` (m²/s³) window by window (``window_s``), a window being in
  manoeuvre with prior probability ``p_man``;
- the three numbers are fitted by EM to the velocity changes over ``window_s`` of real target
  tracks of the AIS sprint pool's **training days** only (``fit``), and may be scaled on its
  validation days (``q_scale``);
- the track is the MAP under that prior, by an iterated extended RTS smoother (Gauss–Newton)
  inside an EM loop over the windows' manoeuvre probabilities (each step's process noise is the
  posterior precision-weighted mixture of the two intensities);
- it starts from a classical track (``ctl``'s declared track), so the start is what a real
  system has, never the truth.

``system`` runs ``ctl`` and then the smoother on ``ctl``'s own problem (wild bearings edited,
effective sd where its correlation estimate says so).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from .retest import Problem


@dataclass(frozen=True)
class Params:
    q_quiet: float  # m²/s³
    q_man: float
    p_man: float
    window_s: float = 60.0
    q_scale: float = 1.0  # applied to both intensities (validation tuning)
    em_iters: int = 6
    ieks_iters: int = 8

    @classmethod
    def load(cls, path: str | Path) -> Params:
        d = json.loads(Path(path).read_text())
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def fit(tracks: np.ndarray, dt: float = 5.0, window_s: float = 60.0, iters: int = 200) -> Params:
    """EM for a two-component zero-mean isotropic Gaussian mixture on the 2-D velocity change over
    ``window_s`` of tracks [P, N, 4] (x, y, course, speed), non-overlapping windows."""
    w = int(round(window_s / dt))
    c, s = tracks[:, :, 2].astype(np.float64), tracks[:, :, 3].astype(np.float64)
    vx, vy = s * np.sin(c), s * np.cos(c)
    dvx = (vx[:, w::w] - vx[:, :-w:w][:, : vx[:, w::w].shape[1]]).ravel()
    dvy = (vy[:, w::w] - vy[:, :-w:w][:, : vy[:, w::w].shape[1]]).ravel()
    ok = np.isfinite(dvx) & np.isfinite(dvy)
    d2 = dvx[ok] ** 2 + dvy[ok] ** 2
    v1, v2, p = float(np.quantile(d2, 0.5)) / 2, float(np.quantile(d2, 0.99)) / 2, 0.05
    for _ in range(iters):
        l1 = (1 - p) * np.exp(-d2 / (2 * v1)) / v1
        l2 = p * np.exp(-d2 / (2 * v2)) / v2
        r = l2 / np.maximum(l1 + l2, 1e-300)
        p = float(r.mean())
        v1 = float(((1 - r) * d2).sum() / (2 * (1 - r).sum()))
        v2 = float((r * d2).sum() / (2 * r.sum()))
    return Params(q_quiet=v1 / window_s, q_man=v2 / window_s, p_man=p, window_s=window_s)


def _trans(dt: float) -> np.ndarray:
    return np.array([[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1.0]])


def _noise(q: float, dt: float) -> np.ndarray:
    a, b, c = dt**3 / 3, dt**2 / 2, dt
    return q * np.array([[a, 0, b, 0], [0, a, 0, b], [b, 0, c, 0], [0, b, 0, c]])


def ieks(pb: Problem, xs: np.ndarray, qk: np.ndarray, iters: int) -> np.ndarray:
    """MAP track [N, 4] (x, y, vx, vy) under per-step intensities ``qk`` [N − 1], by the iterated
    extended RTS smoother from ``xs``. The first state's prior is diffuse and re-centred on the
    current iterate."""
    t, ox, oy, z, v, sigma = pb
    sig2 = float(sigma) ** 2
    n = t.size
    ok = v.astype(bool)
    dts = np.diff(t)
    for _ in range(iters):
        m = np.zeros((n, 4))
        P = np.zeros((n, 4, 4))
        mp = np.zeros((n, 4))
        Pp = np.zeros((n, 4, 4))
        for k in range(n):
            if k == 0:
                mk, Pk = xs[0].copy(), np.diag([1e8, 1e8, 1e2, 1e2])
            else:
                F = _trans(dts[k - 1])
                mk = F @ m[k - 1]
                Pk = F @ P[k - 1] @ F.T + _noise(qk[k - 1], dts[k - 1])
            mp[k], Pp[k] = mk, Pk
            if ok[k]:
                dx, dy = xs[k, 0] - ox[k], xs[k, 1] - oy[k]
                r2 = dx * dx + dy * dy
                H = np.array([dy / r2, -dx / r2, 0.0, 0.0])
                innov = ((z[k] - np.arctan2(dx, dy) + np.pi) % (2 * np.pi) - np.pi) - H @ (
                    mk - xs[k]
                )
                PH = Pk @ H
                S = H @ PH + sig2
                K = PH / S
                mk = mk + K * innov
                Pk = Pk - np.outer(K, PH)
            m[k], P[k] = mk, Pk
        ms = m.copy()
        for k in range(n - 2, -1, -1):
            F = _trans(dts[k])
            G = P[k] @ F.T @ np.linalg.inv(Pp[k + 1])
            ms[k] = m[k] + G @ (ms[k + 1] - mp[k + 1])
        step = float(np.abs(ms[:, :2] - xs[:, :2]).max())
        xs = ms
        if not np.isfinite(step) or step < 0.5:
            break
    return xs


def _intensities(xs: np.ndarray, t: np.ndarray, p: Params) -> tuple[np.ndarray, np.ndarray]:
    """Per-step intensities from the windows' manoeuvre probabilities along ``xs``."""
    q1, q2 = p.q_quiet * p.q_scale, p.q_man * p.q_scale
    n = t.size
    win = np.minimum(((t[:-1] - t[0]) // p.window_s).astype(int), 10**9)
    nw = int(win.max()) + 1
    resp = np.zeros(nw)
    for j in range(nw):
        idx = np.flatnonzero(win == j)
        a, b = idx[0], min(idx[-1] + 1, n - 1)
        dur = max(float(t[b] - t[a]), 1.0)
        d2 = float(np.sum((xs[b, 2:] - xs[a, 2:]) ** 2))
        l1 = (1 - p.p_man) * np.exp(-d2 / (2 * q1 * dur)) / (q1 * dur)
        l2 = p.p_man * np.exp(-d2 / (2 * q2 * dur)) / (q2 * dur)
        resp[j] = l2 / max(l1 + l2, 1e-300)
    prec = (1 - resp[win]) / q1 + resp[win] / q2
    return 1.0 / prec, resp


def smooth(pb: Problem, start: np.ndarray, p: Params) -> tuple[np.ndarray, dict[str, Any]]:
    """The control's track [N, 4] from ``start`` [N, 4] on ``pb``; and a note."""
    t = pb[0]
    xs = np.asarray(start, dtype=np.float64).copy()
    resp = np.zeros(0)
    for _ in range(p.em_iters):
        qk, resp = _intensities(xs, t, p)
        new = ieks(pb, xs, qk, p.ieks_iters)
        if not np.isfinite(new).all():
            break
        xs = new
    return xs, {"manoeuvre_windows": int((resp > 0.5).sum()), "windows": int(resp.size)}


def system(
    pb: Problem,
    priors: dict[str, Any],
    c_states: np.ndarray,
    spc: np.ndarray,
    settings: dict[str, Any],
    p: Params,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]] | None:
    """``ctl`` (``carry.solve_ctl``), then the smoother started from its declared track on
    ``ctl``'s own problem. Returns (control track, ctl track, note), or None when ``ctl`` gives
    no track."""
    from .carry import solve_ctl
    from .corr import MIN_SHARE, edited, effective, estimate

    out = solve_ctl(pb, priors, c_states, spc, settings)
    if out is None:
        return None
    pe, _n = edited(pb)
    share, tau = estimate(pe)
    px = effective(pe, share, tau) if share >= MIN_SHARE else pe
    xs, note = smooth(px, out[0], p)
    note["ctl_spans"] = np.asarray(out[1]).tolist()
    return xs, out[0], note
