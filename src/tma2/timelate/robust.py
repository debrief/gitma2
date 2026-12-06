"""Bearing-error models inside ``ctl``'s fit and evidence (spec 045, the owner's time-late
programme step b).

``ctl`` handles mismatched bearing errors before its search: wild bearings are edited out and
a correlation estimated from second differences widens one sd for every bearing (``corr``).
Here the error model is carried *into* the search. ``Noise`` is a ``float`` (its value is the
sd every plain fit uses, such as the arc model's starts) that also holds the period's error
model; ``retest._resid`` returns ``Noise.residuals(raw)`` for it, so the search's fit, its
score test and the evidence all see the same likelihood. Parts, in the order applied:

* **whiten**: the error is a white part (share 1 − s) plus a first-order Gauss–Markov part
  (share s, correlation exp(−Δt/τ) between valid bearings), (s, τ) from ``corr.estimate`` on
  the bearings themselves; residuals are the Kalman filter's normalised innovations (a linear
  map whose gains depend only on the times, so its log-determinant is a constant of the
  period). Used where s ≥ ``corr.MIN_SHARE``, in place of ``ctl``'s widened sd.
* **bias**: an additive bias Σ β_k P_k(u) (Legendre P0–P2 over the period's valid times),
  β_k ~ N(0, s_b²), marginalised exactly: the residual is [r − Φβ̂ ; β̂ / s_b] with
  β̂ = (Φ'Φ + s_b⁻²I)⁻¹Φ'r, whose squared norm is r'(I + s_b²ΦΦ')⁻¹r.
* **huber**: each bearing's density exp(−ρ_c(r)) / Z_c with Huber's ρ_c; the least-squares
  residual is sign(r)·√(2ρ_c(r)), equal to r where |r| ≤ c. Applied after the bias projection
  (β̂ is the Gaussian estimate: an approximation, with wild bearings edited out in front).

``Noise.log_norm`` is the model's normalising constant relative to ``ctl``'s (which drops
−N/2·log 2πσ²): the same for every history of a period, reported as the evidence part
``noise``. Without a ``Noise`` every path is ``ctl``'s.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
from numba import njit

from .corr import MIN_SHARE, edited, effective, estimate
from .retest import Problem

HUBER_C = 2.0  # spec 010's grid (experiments/20261110-gh-grid/)
BIAS_SD = math.radians(1.0)  # stated prior sd of each bias coefficient
BIAS_ORDER = 3  # Legendre P0, P1, P2
PARTS = frozenset({"whiten", "huber", "bias", "noedit"})


@njit(cache=True)
def _kalman_gains(dt: np.ndarray, share: float, tau: float) -> tuple[np.ndarray, ...]:
    """(φ_i, K_i, √S_i) of the scalar filter for a white (1 − share) + Gauss–Markov (share)
    error in units of σ²; φ_0 = 0."""
    n = dt.size + 1
    phi = np.zeros(n)
    gain = np.zeros(n)
    root = np.zeros(n)
    p = share
    for i in range(n):
        if i == 0:
            pp = share
        else:
            r = math.exp(-dt[i - 1] / tau)
            phi[i] = r
            pp = r * r * p + share * (1.0 - r * r)
        s = pp + (1.0 - share)
        gain[i] = pp / s
        root[i] = math.sqrt(s)
        p = (1.0 - gain[i]) * pp
    return phi, gain, root


@njit(cache=True)
def _whiten(r: np.ndarray, phi: np.ndarray, gain: np.ndarray, root: np.ndarray) -> np.ndarray:
    out = np.empty(r.size)
    a = 0.0
    for i in range(r.size):
        pred = phi[i] * a
        e = r[i] - pred
        out[i] = e / root[i]
        a = pred + gain[i] * e
    return out


def huber_residual(r: np.ndarray, c: float = HUBER_C) -> np.ndarray:
    """sign(r)·√(2ρ_c(r)): r inside c, √(2c|r| − c²) beyond."""
    a = np.abs(r)
    out: np.ndarray = np.where(
        a <= c, r, np.sign(r) * np.sqrt(np.maximum(2.0 * c * a - c * c, 0.0))
    )
    return out


def huber_log_z(c: float = HUBER_C) -> float:
    """log Z_c, Z_c = ∫ exp(−ρ_c(r)) dr = √(2π)·erf(c/√2) + 2·exp(−c²/2)/c."""
    return math.log(
        math.sqrt(2.0 * math.pi) * math.erf(c / math.sqrt(2.0)) + 2.0 * math.exp(-0.5 * c * c) / c
    )


def legendre_basis(t: np.ndarray, order: int = BIAS_ORDER) -> np.ndarray:
    """[N, order] Legendre polynomials of the times mapped to [−1, 1]."""
    span = float(t[-1] - t[0]) if t.size > 1 else 1.0
    u = 2.0 * (t - t[0]) / (span if span > 0 else 1.0) - 1.0
    cols = [np.ones_like(u), u, 1.5 * u * u - 0.5][:order]
    return np.stack(cols, axis=1)


@dataclass
class Whitening:
    share: float
    tau: float
    phi: np.ndarray
    gain: np.ndarray
    root: np.ndarray

    def apply(self, r: np.ndarray) -> np.ndarray:
        out: np.ndarray = _whiten(
            np.ascontiguousarray(r, dtype=np.float64), self.phi, self.gain, self.root
        )
        return out

    @property
    def log_norm(self) -> float:
        return -float(np.sum(np.log(self.root)))


@dataclass
class Bias:
    basis: np.ndarray  # [N, K] in the (whitened) residual space
    proj: np.ndarray  # [K, N]: β̂ (in units of σ) = proj @ r
    scale: float  # s_b / σ
    log_norm: float


class Noise(float):
    """The stated sd (as a float) with the period's error model."""

    whitening: Whitening | None
    bias: Bias | None
    huber: float | None
    count: int

    def __new__(
        cls,
        sigma: float,
        count: int,
        whitening: Whitening | None = None,
        bias: Bias | None = None,
        huber: float | None = None,
    ) -> Noise:
        obj = super().__new__(cls, sigma)
        obj.whitening, obj.bias, obj.huber, obj.count = whitening, bias, huber, count
        return obj

    def residuals(self, raw: np.ndarray) -> np.ndarray:
        """Robust residuals of the valid bearings' raw errors (radians)."""
        if raw.size != self.count:
            raise ValueError(f"{raw.size} bearings, the error model holds {self.count}")
        r = raw / float(self)
        if self.whitening is not None:
            r = self.whitening.apply(r)
        tail = np.zeros(0)
        if self.bias is not None:
            beta = self.bias.proj @ r
            r = r - self.bias.basis @ beta
            tail = beta / self.bias.scale
        if self.huber is not None:
            r = huber_residual(r, self.huber)
        return np.concatenate([r, tail]) if tail.size else r

    def bias_estimate(self, raw: np.ndarray) -> np.ndarray:
        """β̂ in radians (empty without a bias part)."""
        if self.bias is None:
            return np.zeros(0)
        r = raw / float(self)
        if self.whitening is not None:
            r = self.whitening.apply(r)
        out: np.ndarray = (self.bias.proj @ r) * float(self)
        return out

    @property
    def log_norm(self) -> float:
        out = 0.0
        if self.whitening is not None:
            out += self.whitening.log_norm
        if self.bias is not None:
            out += self.bias.log_norm
        if self.huber is not None:
            out -= self.count * (huber_log_z(self.huber) - 0.5 * math.log(2.0 * math.pi))
        return out

    def describe(self) -> dict[str, Any]:
        return {
            "sigma": float(self),
            "bearings": self.count,
            "share": None if self.whitening is None else self.whitening.share,
            "tau_s": None if self.whitening is None else self.whitening.tau,
            "huber": self.huber,
            "bias_sd": None if self.bias is None else self.bias.scale * float(self),
            "log_norm": self.log_norm,
        }


def build_noise(
    t_valid: np.ndarray,
    sigma: float,
    share: float = 0.0,
    tau: float = 0.0,
    huber: float | None = None,
    bias_sd: float | None = None,
) -> Noise:
    """The error model for valid bearings at ``t_valid`` (whitened where share > 0)."""
    n = int(t_valid.size)
    w = None
    if share > 0.0 and tau > 0.0:
        phi, gain, root = _kalman_gains(
            np.diff(t_valid).astype(np.float64), float(share), float(tau)
        )
        w = Whitening(float(share), float(tau), phi, gain, root)
    b = None
    if bias_sd is not None:
        basis = legendre_basis(t_valid.astype(np.float64))
        if w is not None:
            basis = np.stack([w.apply(basis[:, k]) for k in range(basis.shape[1])], axis=1)
        scale = float(bias_sd) / float(sigma)
        a = basis.T @ basis + np.eye(basis.shape[1]) / scale**2
        proj = np.linalg.solve(a, basis.T)
        _s, logdet = np.linalg.slogdet(np.eye(basis.shape[1]) + scale**2 * (basis.T @ basis))
        b = Bias(basis, proj, scale, -0.5 * float(logdet))
    return Noise(float(sigma), n, w, b, huber)


def problem(pb: Problem, parts: frozenset[str] | set[str]) -> tuple[Problem, dict[str, Any]]:
    """The problem a variant searches, and what was estimated. No parts: ``ctl``'s problem
    (edited, widened where the correlated share is at least ``MIN_SHARE``), byte for byte."""
    unknown = set(parts) - PARTS
    if unknown:
        raise ValueError(f"unknown parts {sorted(unknown)}")
    if "noedit" in parts:
        pe, n_edit = pb, 0
    else:
        pe, n_edit = edited(pb)
    share, tau = estimate(pe)
    corr = share >= MIN_SHARE
    info: dict[str, Any] = {"edited": n_edit, "share": share, "tau_s": tau}
    if "whiten" in parts:
        base = pe
    else:
        base = effective(pe, share, tau) if corr else pe
    whiten = "whiten" in parts and corr
    huber = HUBER_C if "huber" in parts else None
    bias_sd = BIAS_SD if "bias" in parts else None
    if not whiten and huber is None and bias_sd is None:
        info["model"] = None
        return base, info
    t, ox, oy, z, v, sigma = base
    ok = v.astype(bool)
    noise = build_noise(
        t[ok], float(sigma), share if whiten else 0.0, tau if whiten else 0.0, huber, bias_sd
    )
    info["model"] = noise.describe()
    return (t, ox, oy, z, v, noise), info
