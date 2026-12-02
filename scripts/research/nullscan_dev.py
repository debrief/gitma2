"""A declaration calibrated on the scan statistic's own null (research note 16, follow-on B;
development work on a spent seed, nothing registered).

For a period it takes the elimination path the standing control stored (its best history and
then, repeatedly, the best history with one manoeuvre fewer, down to none), refits each
history, and asks of each, from the fewest manoeuvres upwards: *are the residuals consistent
with noise, or is there a further manoeuvre?* The statistic is the largest first-order saving
a small course and speed change would give at any candidate time (``retest.candidates``'s
score test), over the residual mean square, so the stated bearing sd cancels. Its null
distribution is simulated on the period's own geometry: noise drawn with the error
correlation the control estimated, projected off the fitted parameters. The declared history
is the first, from the fewest manoeuvres upwards, whose statistic is under the null's
(1 − α) quantile.

Beside it, from the stored evidences alone: the control's own rule (margin 1) and margin 5,
both at a quiet probability of 0.01.

    uv run python scripts/research/nullscan_dev.py <record dir> <split> <pack> <count> <out.json>
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from ghost_audit import _match
from ghost_common import P, ghost, periods, range_errors

from tma2.timelate.arc import start_from_track
from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
from tma2.timelate.prior import ManoeuvrePrior, log_prior
from tma2.timelate.retest import (
    CANDIDATE_EVERY,
    CLEAR,
    NEW_DURATION,
    Problem,
    Structure,
    _jacobian,
    _pack,
    _resid,
    _unpack,
    joint_fit,
)

ALPHAS = (0.01, 0.02, 0.05, 0.1, 0.2)
DRAWS = 400
STARTS = (0.5, 0.7, 1.0, 1.4, 2.0)
QUIET = 0.01


def scan_bases(pb: Problem, s: Structure) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(r [n], Q [n, p], U [n, 2 T]): the fit's residuals over the valid bearings, an
    orthonormal basis of its Jacobian, and per candidate time an orthonormal pair spanning
    what a small course and speed change there adds."""
    t_end = float(pb[0][-1])
    m = s.spans.shape[0]
    x = _pack(s.theta, s.spans)

    def f(y: np.ndarray) -> np.ndarray:
        th, sp = _unpack(y, m)
        return _resid(pb, th, sp)

    r = f(x)
    q, _ = np.linalg.qr(_jacobian(f, x, r, np.arange(4 + 2 * m), m))
    us = []
    for c in np.arange(CLEAR + NEW_DURATION / 2, t_end - CLEAR - NEW_DURATION / 2, CANDIDATE_EVERY):
        a, b = c - NEW_DURATION / 2, c + NEW_DURATION / 2
        if m and bool(((s.spans[:, 0] - CLEAR < b) & (s.spans[:, 1] + CLEAR > a)).any()):
            continue
        k = int(np.searchsorted(s.spans[:, 0], a)) if m else 0
        sp = np.insert(s.spans, k, [a, b], axis=0)
        cols = []
        for j, h in ((0, 1e-4), (1, 1e-3)):
            th = np.insert(s.theta, 4 + 2 * k, [0.0, 0.0])
            th[4 + 2 * k + j] = h
            cols.append((_resid(pb, th, sp) - r) / h)
        d = np.stack(cols, axis=1)
        d = d - q @ (q.T @ d)
        u, sv, _ = np.linalg.svd(d, full_matrices=False)
        if sv[-1] > 1e-9 * sv[0]:
            us.append(u)
    u_all = np.concatenate(us, axis=1) if us else np.zeros((r.size, 0))
    return r, q, u_all


def statistic(r: np.ndarray, u: np.ndarray, dof: int) -> float:
    """The largest saving over the residual mean square (0 with no candidate time)."""
    if u.shape[1] == 0:
        return 0.0
    p = (u.T @ r).reshape(-1, 2)
    return float((p * p).sum(axis=1).max() / (float(r @ r) / dof))


def null_quantiles(
    q: np.ndarray,
    u: np.ndarray,
    valid: np.ndarray,
    share: float,
    rho: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """The statistic's (1 − α) quantiles under noise alone: white, or white plus a
    first-order correlated part of the given share of the variance."""
    n_all = valid.shape[0]
    e = rng.standard_normal((DRAWS, n_all))
    if share > 0.0:
        w = rng.standard_normal((DRAWS, n_all))
        ar = np.empty_like(w)
        ar[:, 0] = w[:, 0]
        c = math.sqrt(1.0 - rho * rho)
        for i in range(1, n_all):
            ar[:, i] = rho * ar[:, i - 1] + c * w[:, i]
        e = math.sqrt(1.0 - share) * e + math.sqrt(share) * ar
    e = e[:, valid]
    res = e - (e @ q) @ q.T
    dof = res.shape[1] - q.shape[1]
    if u.shape[1] == 0:
        return np.zeros(len(ALPHAS))
    p = (res @ u).reshape(DRAWS, -1, 2)
    s = (p * p).sum(axis=2).max(axis=1) / ((res * res).sum(axis=1) / dof)
    out: np.ndarray = np.quantile(s, [1.0 - a for a in ALPHAS])
    return out


def _with_quiet(ev: float, legs: float, m: int) -> float:
    if m:
        return ev + math.log(1.0 - QUIET)
    return ev - legs + math.log(QUIET + (1.0 - QUIET) * math.exp(legs))


def _declared(ev: list[float], margin: float) -> int:
    i = 0
    while i + 1 < len(ev) and ev[i] - ev[i + 1] < margin:
        i += 1
    return i


def run(p: P, h: dict, priors: dict[str, ManoeuvrePrior], rng: np.random.Generator) -> dict:  # type: ignore[type-arg]
    prior = priors[h["prior"].split("/")[1]]
    pe, n_edit = edited(p.pb)
    share, tau = estimate(pe)
    use = share >= MIN_SHARE
    px = effective(pe, share, tau) if use else pe
    dt = float(np.median(np.diff(p.t)))
    rho = math.exp(-dt / tau) if use and tau > 0 else 0.0
    valid = px[4].astype(bool)
    t_end = float(p.t[-1])
    rows = []
    for e in h["path"]:
        spans = np.array(e["spans"], dtype=np.float64).reshape(-1, 2)
        kinds = np.array(e["kinds"], dtype=bool).reshape(-1, 2)
        best, best_post, legs = None, -np.inf, 0.0
        for lam in STARTS:
            g = ghost(p.own, p.tgt, lam)
            f = joint_fit(
                px, start_from_track(g, p.t, spans), spans, free_changes=kinds, prior=prior
            )
            r0 = float(np.hypot(f.theta[0] - p.own[0, 0], f.theta[1] - p.own[0, 1]))
            parts = log_prior(prior, f.theta, f.spans, kinds, t_end, r0)
            post = -0.5 * f.cost + sum(parts.values())
            if post > best_post:
                best, best_post, legs = f, post, float(parts["legs"])
        assert best is not None
        r, q, u = scan_bases(px, best)
        dof = r.size - q.shape[1]
        err = range_errors(best.states, p)
        invented, missed = _match(best.spans, p.spans)
        rows.append(
            {
                "manoeuvres": int(spans.shape[0]),
                "evidence": float(e["evidence"]),
                "evidence_quiet": _with_quiet(float(e["evidence"]), legs, int(spans.shape[0])),
                "cost": float(best.cost),
                "statistic": statistic(r, u, dof),
                "null": [
                    float(x) for x in null_quantiles(q, u, valid, share if use else 0.0, rho, rng)
                ],
                "candidates": int(u.shape[1] // 2),
                "abs_log_range": float(np.median(np.abs(err))),
                "invented": len(invented),
                "missed": len(missed),
            }
        )
    ev = [r["evidence_quiet"] for r in rows]
    decl = {"ctl-d1": _declared(ev, 1.0), "ctl-d5": _declared(ev, 5.0), "top": 0}
    for j, a in enumerate(ALPHAS):
        i = len(rows) - 1
        while i > 0 and rows[i]["statistic"] > rows[i]["null"][j]:
            i -= 1
        decl[f"null-{a:g}"] = i
    return {
        "ordinal": p.ordinal,
        "seconds": t_end,
        "true": int(p.spans.shape[0]),
        "own_turns": int(p.own_turns.shape[0]),
        "edited": n_edit,
        "share": share,
        "stored_declared": int(h["declared"]["d1-q0.01"]),
        "path": rows,
        "declared": decl,
    }


def main() -> None:
    rec_dir, split, pack, count, out = sys.argv[1:6]
    recs = {
        r["ordinal"]: r for r in json.loads((Path(rec_dir) / f"{split}.periods.json").read_text())
    }
    priors = {
        "v3": ManoeuvrePrior.from_ranges(
            json.loads(Path("configs/timelate/tl-ranges.json").read_text()), 3
        ),
        "broad": ManoeuvrePrior.from_ranges(
            json.loads(Path("configs/timelate/tl-broad.json").read_text()), 3
        ),
    }
    done = json.loads(Path(out).read_text()) if Path(out).exists() else []
    seen = {d["ordinal"] for d in done}
    for p in periods(pack, 0, int(count)):
        r = recs.get(p.ordinal)
        if r is None or p.ordinal in seen or "ctl" not in r["histories"]:
            continue
        rng = np.random.default_rng([341, p.ordinal])
        done.append(run(p, r["histories"]["ctl"], priors, rng))
        if len(done) % 10 == 0:
            Path(out).write_text(json.dumps(done))
            print(len(done), flush=True)
    Path(out).write_text(json.dumps(done))


if __name__ == "__main__":
    main()
