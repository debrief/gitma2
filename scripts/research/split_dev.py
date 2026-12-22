"""Research note 21: leg splitters on the same simulated periods (development, spent seed 341).

One shard of one split, every classical system started from nothing and no truth read:

* ``control``: the time-late control's evidence search (two priors, pooled) from one start, a
  one-leg fit bounded by the prior (the best of 24 nominal states), then its elimination path;
* ``starts3``: the same from the three best distinct starts;
* ``swap``: the same as ``control`` and, when no single move helps, two-step moves (one
  manoeuvre out and one in, or two in);
* ``net``: spec 016's trained model (seed 1, the demonstrator's ONNX file): spans from its
  manoeuvre probability at each threshold, alone and refitted by the arc model with Annex B's
  prior (kinds by evidence, times free, no search).

A split is a pack directory; a name ending in ``L`` drops the bearings of ownship's turns and
of the 120 s after each (the demonstrator's default). ``export`` writes the periods for
``split_joined.mjs``.

    python scripts/research/split_dev.py export <work> <split> <count>
    python scripts/research/split_dev.py control|starts3|swap|net|detect <work> <split> <count> <k> <K>
"""  # noqa: E501

from __future__ import annotations

import dataclasses
import json
import pickle
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import ghost_common
import numpy as np
import split_fast

from tma2.timelate.arc import start_from_track
from tma2.timelate.corr import MIN_SHARE, edited, effective, estimate
from tma2.timelate.hedge import elimination_path, pool, with_quiet
from tma2.timelate.learned import spans_from_logit, token_times
from tma2.timelate.prior import ManoeuvrePrior
from tma2.timelate.retest import Problem, joint_fit, log_evidence
from tma2.timelate.search import (
    History,
    _additions,
    _rekind,
    _removals,
    _score,
    candidate_set,
    evidence_search,
)

NONE, NO_KINDS = np.zeros((0, 2)), np.zeros((0, 2), dtype=bool)
LOSS_S, STEPS, MOST, TOP = 120.0, 12, 10, 10
THRESHOLDS = (0.2, 0.3, 0.5)
NET = "site/static/demo-data/tlm-s1.onnx"
PRIORS = {
    k: ManoeuvrePrior.from_ranges(json.loads(Path(f"configs/timelate/{f}.json").read_text()), 3)
    for k, f in (("v3", "tl-ranges"), ("broad", "tl-broad"))
}


def periods(work: str, split: str, count: int) -> Iterator[ghost_common.P]:
    lost = split.endswith("L")
    pack = Path(work) / (split[:-1] if lost else split) / "train.f32pack"
    for p in ghost_common.periods(str(pack), 0, count):
        if lost:
            v = p.valid.copy()
            for a, b in p.own_turns:
                v[(p.t >= a) & (p.t <= b + LOSS_S)] = False
            p = dataclasses.replace(p, valid=v)
        yield p


def starts(pb: Problem, prior: Any, top: int) -> list[np.ndarray]:
    """The best ``top`` distinct one-leg fits to the posterior from 24 nominal states, on every
    sixth row (a fit to the bearings alone can run away to infinite range)."""
    t, ox, oy, z, v, s = pb
    st = 6
    q = (t[::st], ox[::st], oy[::st], z[::st], v[::st], s / np.sqrt(st))
    z0 = z[v.astype(bool)][0]
    fits = []
    for r in (3e3, 8e3, 2e4):
        for c in np.arange(8) * np.pi / 4:
            th = np.array([ox[0] + r * np.sin(z0), oy[0] + r * np.cos(z0), c, 6.0])
            f = joint_fit(q, th, NONE, NO_KINDS, prior=prior, iterations=20)
            fits.append((log_evidence(q, f, NO_KINDS, prior)["total"], f.theta))
    fits = sorted((x for x in fits if np.isfinite(x[0])), key=lambda x: -x[0])

    def far(a: np.ndarray, b: np.ndarray) -> bool:
        ra, rb = (np.hypot(x[0] - ox[0], x[1] - oy[0]) for x in (a, b))
        return bool(abs(np.log(ra / rb)) > 0.2 or abs(np.angle(np.exp(1j * (a[2] - b[2])))) > 0.3)

    keep: list[np.ndarray] = []
    for _e, th in fits:
        if all(far(th, k) for k in keep):
            keep.append(th)
        if len(keep) == top:
            break
    return keep


def _finite(hs: list[History]) -> list[History]:
    return [h for h in hs if np.isfinite(h.evidence)]


def swaps(pb: Problem, h: History, prior: Any, rounds: int = 3) -> list[History]:
    """Two-step moves from a history no single move improves, each followed by single moves
    until none helps."""
    seen: list[History] = []
    cur = h
    for _ in range(rounds):
        moves = [x for b in _finite(_removals(pb, cur, prior)) for x in _additions(pb, b, prior)]
        if len(cur.kinds) < MOST - 1:
            one = sorted(_finite(_additions(pb, cur, prior)), key=lambda x: -x.evidence)
            moves += [x for b in one[:2] for x in _additions(pb, b, prior)]
        seen += moves
        best = max(_finite(moves), key=lambda x: x.evidence, default=None)
        if best is None or best.evidence <= cur.evidence + 0.1:
            break
        cur = best
        while True:
            mv = _removals(pb, cur, prior) + _rekind(pb, cur, prior)
            if len(cur.kinds) < MOST:
                mv += _additions(pb, cur, prior)
            seen += mv
            b = max(_finite(mv), key=lambda x: x.evidence, default=None)
            if b is None or b.evidence <= cur.evidence + 1e-6:
                break
            cur = b
        seen.append(cur)
    return seen


def prepared(pb: Problem) -> Problem:
    """The control's own preparation: wild bearings out, and a wider sd where the bearings show
    correlated error. Every history is judged on this problem, so evidences compare."""
    pe, _n = edited(pb)
    share, tau = estimate(pe)
    return effective(pe, share, tau) if share >= MIN_SHARE else pe


def search(pb: Problem, system: str) -> tuple[list[History], list[History]]:
    """(pooled candidates, the first one's elimination path)."""
    px = prepared(pb)
    sets = []
    for key, prior in PRIORS.items():
        seen: list[History] = []
        for th in starts(px, prior, 3 if system == "starts3" else 1):
            seen += evidence_search(px, th, NONE, prior, MOST, STEPS)[1]
        if system == "swap":
            seen += swaps(px, max(_finite(seen), key=lambda h: h.evidence), prior)
        sets.append([(h, key) for h, _p in candidate_set(seen, top=TOP)])
    c = pool(sets, TOP)
    return [h for h, _ in c], elimination_path(px, c[0][0], PRIORS[c[0][1]])


def record(h: History) -> dict[str, Any]:
    return {"spans": h.fit.spans, "theta": h.fit.theta, "kinds": h.kinds, "cost": h.fit.cost,
            "ev": h.evidence, "evq": with_quiet(h, 0.01),
            "states": h.fit.states.astype(np.float32)}  # fmt: skip


class Net:
    def __init__(self) -> None:
        import onnxruntime

        self.ses = onnxruntime.InferenceSession(NET)

    def __call__(self, p: ghost_common.P) -> tuple[np.ndarray, np.ndarray]:
        """(manoeuvre probability per 30 s token, the model's own track [rows, 4])."""
        n, v = len(p.t), p.valid.astype(np.float64)
        th = float(p.z[p.valid][0])
        c, s = np.cos(th), np.sin(th)
        dx, dy = (np.diff(p.own[:, j], prepend=p.own[0, j]) for j in (0, 1))
        tk = np.arange(n) * 5.0
        f = np.zeros((1, 1440, 9), dtype=np.float32)
        f[0, :n] = np.stack(
            [np.sin(p.z - th) * v, np.cos(p.z - th) * v, (dx * c - dy * s) / 100,
             (dy * c + dx * s) / 100, v, np.full(n, np.log(p.sigma / np.radians(1.0))),
             np.where(tk > 0, 0.5, 0.0), tk / 7200, np.full(n, n * 5 / 7200)], axis=1,
        )  # fmt: skip
        mask = np.zeros((1, 1440), dtype=bool)
        mask[0, :n] = True
        mean, _lv, logit = self.ses.run(None, {"features": f, "mask": mask})
        toks = -(-n // 6)
        last = np.minimum(np.arange(0, n, 6) + 5, n - 1)
        lr, vx, vy = (np.interp(np.arange(n), last, mean[0, :toks, j]) for j in range(3))
        zi = np.interp(np.arange(n), np.flatnonzero(p.valid), np.unwrap(p.z[p.valid]))
        win = np.lib.stride_tricks.sliding_window_view(np.pad(zi, 3, mode="edge"), 7)
        zs, r = np.median(win, axis=1), 1e4 * np.exp(lr)
        track = np.stack([p.own[:, 0] + r * np.sin(zs), p.own[:, 1] + r * np.cos(zs),
                          10 * (vx * c + vy * s), 10 * (vy * c - vx * s)], axis=1)  # fmt: skip
        return 1.0 / (1.0 + np.exp(-logit[0, :toks].astype(np.float64))), track


def filled(p: ghost_common.P, least: int = 6, side: int = 24) -> ghost_common.P:
    """The period with every block of ``least`` or more lost bearings filled, for the network
    only (it never met such blocks in training): a cubic through up to ``side`` bearings either
    side, plus noise at the stated sd. No system fits its track to the filled bearings."""
    v, z = p.valid, p.z.copy()
    u = np.full(len(z), np.nan)
    u[v] = np.unwrap(p.z[v])
    noise = np.random.default_rng(p.ordinal).normal(0, p.sigma, len(z))
    out, gone = v.copy(), np.flatnonzero(~v)
    for run in np.split(gone, np.flatnonzero(np.diff(gone) > 1) + 1):
        i = np.r_[np.flatnonzero(v[: run[0]])[-side:],
                  run[-1] + 1 + np.flatnonzero(v[run[-1] + 1 :])[:side]] if len(run) else run  # fmt: skip
        if len(run) < least or i[0] > run[0] or i[-1] < run[-1]:
            continue
        c = np.polyfit((i - run[0]) / 50, u[i], 3 if len(i) > 20 else 1)
        z[run] = np.polyval(c, (run - run[0]) / 50) + noise[run]
        out[run] = True
    return dataclasses.replace(p, z=z, valid=out)


def net_spans(prob: np.ndarray, threshold: float, rows: int) -> np.ndarray:
    out: np.ndarray = np.asarray(
        spans_from_logit(prob, token_times(rows, 5.0, 6), threshold=threshold)
    ).reshape(-1, 2)
    return out


def refit(pb: Problem, spans: np.ndarray, track: np.ndarray, prior: Any) -> History:
    """The arc model with the prior at given manoeuvres: kinds by evidence, no search."""
    sp, end = spans.astype(np.float64).copy(), float(pb[0][-1])
    for i in range(len(sp)):
        sp[i, 1] = min(max(sp[i, 1], sp[i, 0] + 20), end)
        sp[i, 0] = min(sp[i, 0], sp[i, 1] - 20)
    if len(sp) > 1:
        sp = sp[np.r_[True, sp[1:, 0] >= sp[:-1, 1]]]
    kinds = np.zeros((len(sp), 2), dtype=bool)
    kinds[:, 0] = True
    best = _score(pb, start_from_track(track, pb[0], sp), sp, kinds, prior)
    for i in range(len(sp)):
        for alt in ((False, True), (True, True)):
            k = best.kinds.copy()
            k[i] = alt
            h = _score(pb, best.fit.theta, best.fit.spans, k, prior)
            if h.evidence > best.evidence:
                best = h
    return best


def main() -> None:
    what, work, split, count = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    split_fast.patch()
    if what == "export":
        out = [
            {"ordinal": p.ordinal, "t_s": p.t.tolist(), "bearing_rad": p.z.tolist(),
             "own_x_m": p.own[:, 0].tolist(), "own_y_m": p.own[:, 1].tolist(),
             "sigma_rad": p.sigma, "bearing_valid": [int(x) for x in p.valid]}
            for p in periods(work, split, count)
        ]  # fmt: skip
        Path(work, f"{split}.json").write_text(json.dumps(out))
        return
    k, shards = int(sys.argv[5]), int(sys.argv[6])
    net = Net() if what == "net" else None
    done: list[dict[str, Any]] = []
    for p in periods(work, split, count):
        if p.ordinal % shards != k:
            continue
        t0 = time.perf_counter()
        r: dict[str, Any] = {"ordinal": p.ordinal}
        if net is not None:
            prob, track = net(p)
            r.update(prob=prob, direct=track)
            runs = [("", prob, track)]
            if split.endswith("L"):
                runs.append(("filled", *net(filled(p))))
                r.update(prob_filled=runs[1][1], direct_filled=runs[1][2])
            px = prepared(p.pb)
            for tag, pr, tr in runs:
                for q in THRESHOLDS:
                    spans = net_spans(pr, q, len(p.t))
                    r[f"fit{q}{tag}"] = record(refit(px, spans, tr, PRIORS["v3"]))
        elif what == "detect":
            from tma2.timelate.detect import detectability

            r["detectability"] = detectability(p.pb, p.spans, p.kinds)[0]
        else:
            cands, path = search(p.pb, what)
            r.update(cands=[record(h) for h in cands], path=[record(h) for h in path])
        r["took"] = time.perf_counter() - t0
        done.append(r)
    Path(work, f"{what}-{split}-{k}.pkl").write_bytes(pickle.dumps(done))


if __name__ == "__main__":
    main()
