"""Ghost audit of a stored time-late record (research note 16, follow-on A2; development work
on a spent seed, nothing registered).

For every period of a split it takes the history the standing control declared
(``ctl``'s elimination path at margin 1, quiet probability 0.01, as stored in the record),
refits it to the period's bearings under the prior the record names (from five starts, the
truth's ghosts at five range scales; the best posterior is kept) and asks three questions:

1. Are the manoeuvres it invented (no true manoeuvre within ``TOL`` s) at ownship turns more
   often than their share of the period's time would give by chance?
2. Is the declared track a ghost: range off by one factor λ along the whole period?
3. Does an invented manoeuvre at an ownship turn carry the velocity step a ghost needs,
   (1 − λ) Δv_O, in direction and size?

    uv run python scripts/research/ghost_audit.py <record dir> <split> <pack> <count> <out.json> [system]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from ghost_common import P, ghost, periods, range_errors

from tma2.timelate.arc import start_from_track
from tma2.timelate.prior import ManoeuvrePrior, log_prior
from tma2.timelate.retest import joint_fit

TOL = 120.0
STARTS = (0.5, 0.7, 1.0, 1.4, 2.0)


def _dist(mid: float, spans: np.ndarray) -> float:
    """Distance in time from ``mid`` to the nearest span (0 inside one; inf if none)."""
    if spans.shape[0] == 0:
        return float("inf")
    return float(np.min(np.maximum(np.maximum(spans[:, 0] - mid, mid - spans[:, 1]), 0.0)))


def _match(a: np.ndarray, b: np.ndarray) -> tuple[list[int], list[int]]:
    """Indices of ``a`` with no partner in ``b`` and of ``b`` with none in ``a``: greedy
    pairing of span mid-times within ``TOL``."""
    ma, mb = a.mean(axis=1) if a.size else np.zeros(0), b.mean(axis=1) if b.size else np.zeros(0)
    free = list(range(mb.shape[0]))
    lone = []
    for i, x in enumerate(ma):
        best = min(free, key=lambda j: abs(mb[j] - x), default=None)
        if best is not None and abs(mb[best] - x) <= TOL:
            free.remove(best)
        else:
            lone.append(i)
    return lone, free


def _step(states: np.ndarray, t: np.ndarray, span: np.ndarray) -> np.ndarray:
    """Velocity after a span minus velocity before it."""
    ia = max(int(np.searchsorted(t, span[0], side="right")) - 1, 0)
    ib = min(int(np.searchsorted(t, span[1], side="left")), t.shape[0] - 1)
    out: np.ndarray = states[ib, 2:4] - states[ia, 2:4]
    return out


def _near_share(p: P) -> float:
    """Share of the period's time within ``TOL`` of an ownship turn: the chance rate for a
    manoeuvre placed without regard to the ownship."""
    if p.own_turns.shape[0] == 0:
        return 0.0
    near = np.array([_dist(float(x), p.own_turns) <= TOL for x in p.t])
    return float(near.mean())


def audit(p: P, entry: dict, priors: dict[str, ManoeuvrePrior]) -> dict:  # type: ignore[type-arg]
    spans = np.array(entry["spans"], dtype=np.float64).reshape(-1, 2)
    kinds = np.array(entry["kinds"], dtype=bool).reshape(-1, 2)
    prior = priors[entry["prior"].split("/")[1]]
    pb, t_end = p.pb, float(p.t[-1])
    best, best_post = None, -np.inf
    for lam in STARTS:
        g = ghost(p.own, p.tgt, lam)
        f = joint_fit(pb, start_from_track(g, p.t, spans), spans, free_changes=kinds, prior=prior)
        r0 = float(np.hypot(f.theta[0] - p.own[0, 0], f.theta[1] - p.own[0, 1]))
        post = -0.5 * f.cost + sum(log_prior(prior, f.theta, f.spans, kinds, t_end, r0).values())
        if post > best_post:
            best, best_post = f, post
    assert best is not None
    e = range_errors(best.states, p)
    lam_hat = float(np.exp(np.median(e)))
    invented, missed = _match(best.spans, p.spans)
    rows = []
    for i in invented:
        sp = best.spans[i]
        d = _dist(float(sp.mean()), p.own_turns)
        row = {"at_s": float(sp.mean()), "to_own_turn_s": d, "near": bool(d <= TOL)}
        if d <= TOL:
            k = int(np.argmin(np.abs(p.own_turns.mean(axis=1) - sp.mean())))
            dvo = _step(p.own, p.t, p.own_turns[k])
            dvg = _step(best.states, p.t, sp)
            need = (1.0 - lam_hat) * dvo
            den = float(np.linalg.norm(dvg) * np.linalg.norm(need))
            row["cos_to_ghost_step"] = float(dvg @ need / den) if den > 0 else float("nan")
            row["size_over_ghost_step"] = float(
                np.linalg.norm(dvg) / max(np.linalg.norm(need), 1e-9)
            )
            row["dv_mps"] = float(np.linalg.norm(dvg))
        rows.append(row)
    true_at_turn = [bool(_dist(float(s.mean()), p.own_turns) <= TOL) for s in p.spans]
    return {
        "ordinal": p.ordinal,
        "seconds": t_end,
        "own_turns": int(p.own_turns.shape[0]),
        "near_share": _near_share(p),
        "true": int(p.spans.shape[0]),
        "declared": int(best.spans.shape[0]),
        "missed": [int(j) for j in missed],
        "missed_at_own_turn": [bool(true_at_turn[j]) for j in missed],
        "true_at_own_turn": true_at_turn,
        "right": bool(not invented and not missed),
        "lambda": lam_hat,
        "log_range_iqr": float(np.subtract(*np.percentile(e, [75, 25]))),
        "abs_log_range_median": float(np.median(np.abs(e))),
        "cost": float(best.cost),
        "invented": rows,
    }


def main() -> None:
    rec_dir, split, pack, count, out = sys.argv[1:6]
    system = sys.argv[6] if len(sys.argv) > 6 else "ctl"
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
        if r is None or p.ordinal in seen or system not in r["histories"]:
            continue
        h = r["histories"][system]
        if system == "ctl":  # the declared history; any other system: its first candidate
            entry = dict(h["path"][h["declared"]["d1-q0.01"]])
            entry["prior"] = h["prior"]
        else:
            entry = h
        if not np.allclose(np.array(r["true"]).reshape(-1, 2), p.spans):
            raise SystemExit(f"period {p.ordinal}: the pack is not the record's")
        done.append(audit(p, entry, priors))
        if len(done) % 10 == 0:
            Path(out).write_text(json.dumps(done, indent=1))
            print(len(done), flush=True)
    Path(out).write_text(json.dumps(done, indent=1))


if __name__ == "__main__":
    main()
