"""Drifting (time-correlated) bearing errors and the leg splitter: development readings.

For a run of periods of one split of a spec 055 plan, under each way of treating the errors:

* ``wide``: what the splitter does today (``split_dev.prepared``: wild bearings out, a wider
  sd where the bearings' second differences show correlated error);
* ``white``: the bearings whitened for a first-order correlated error estimated the same way
  (spec 045's model);
* ``oracle``: whitened with the condition's true share and time (a reading, never a system);
* ``plain``: wild bearings out and nothing else.

Stored per treatment: what was estimated, the fit told the true turns (times held; then free,
to the posterior), each true turn's detectability (the rise in the whitened cost when it is
left out), the search's candidates and elimination path, and the network's turns refitted.
``drift_read.py`` forms the systems offline. Development only: used seeds, nothing registered.

    python scripts/research/drift_dev.py --plan configs/split/fresh-413.json --split man2-corr \\
        --start 0 --n 10 --work <dir> --out <file.json> [--share 0.5 --tau 60]
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import split_dev as sd
import split_fast
import split_fresh as sf
import split_read as sr
from judge_fresh import pack

from tma2.timelate import retest
from tma2.timelate.corr import MIN_SHARE, edited, estimate
from tma2.timelate.hedge import elimination_path, pool
from tma2.timelate.retest import Problem, joint_fit
from tma2.timelate.robust import Noise, build_noise
from tma2.timelate.run import history_reference
from tma2.timelate.search import candidate_set, evidence_search


def resid(pb: Problem, theta: np.ndarray, spans: np.ndarray) -> np.ndarray:
    """``split_fast.resid`` with an error model applied where the sd carries one."""
    t, ox, oy, z, v, sigma = pb
    if not isinstance(sigma, Noise):
        return split_fast.resid(pb, theta, spans)
    raw = split_fast.resid((t, ox, oy, z, v, 1.0), theta, spans)
    return sigma.residuals(raw)


def whitened(pe: Problem, share: float, tau: float) -> Problem:
    t, ox, oy, z, v, sigma = pe
    return (t, ox, oy, z, v, build_noise(t[v.astype(bool)], float(sigma), share, tau))


def treatments(pb: Problem, oracle: tuple[float, float] | None) -> dict[str, Problem]:
    pe, _n = edited(pb)
    share, tau = estimate(pe)
    out = {"plain": pe, "wide": sd.prepared(pb)}
    out["white"] = whitened(pe, share, tau) if share >= MIN_SHARE else pe
    if oracle is not None:
        out["oracle"] = whitened(pe, *oracle)
    return out


def chi2(px: Problem, theta: np.ndarray, spans: np.ndarray) -> float:
    n = int(px[4].astype(bool).sum())
    r = retest._resid(px, theta, spans)[:n]
    return float(r @ r)


def detect(px: Problem, spans: np.ndarray, kinds: np.ndarray, theta: np.ndarray) -> list[float]:
    """The rise in the treatment's χ² when each true turn is left out (times free, started at
    the full fit without that turn's changes)."""
    full = chi2(px, theta, spans)
    out = []
    for i in range(len(spans)):
        keep = np.arange(len(spans)) != i
        th0 = np.concatenate([theta[:4], theta[4:].reshape(-1, 2)[keep].ravel()])
        f = joint_fit(px, th0, spans[keep], free_changes=kinds[keep])
        out.append(max(chi2(px, f.theta, f.spans) - full, 0.0))
    return out


def search(px: Problem) -> tuple[list[Any], list[Any]]:
    """``split_dev.search`` on a prepared problem."""
    sets = []
    for key, prior in sd.PRIORS.items():
        seen: list[Any] = []
        for th in sd.starts(px, prior, 1):
            seen += evidence_search(px, th, sd.NONE, prior, sd.MOST, sd.STEPS)[1]
        sets.append([(h, key) for h, _p in candidate_set(seen, top=sd.TOP)])
    c = pool(sets, sd.TOP)
    return [h for h, _ in c], elimination_path(px, c[0][0], sd.PRIORS[c[0][1]])


def main() -> None:
    ap = argparse.ArgumentParser()
    for k in ("plan", "split", "work", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--share", type=float)
    ap.add_argument("--tau", type=float)
    ap.add_argument("--condition")
    ap.add_argument("--ranges")
    a = ap.parse_args()
    split_fast.patch()
    retest._resid = resid
    plan = json.loads(Path(a.plan).read_text())
    sp = dict(plan["splits"].get(a.split, {}))
    if a.ranges:  # a split the plan does not hold: the same seed under another condition
        sp = {"ranges": a.ranges, "condition": a.condition, "bearing_loss": False}
    lost = bool(sp["bearing_loss"])
    if "real" in sp:
        ps = [p for p, _ in sf.real_periods(sp["real"], sp["ranges"], a.start, a.n, lost)]
    else:
        f = pack(Path(a.work), sp["ranges"], sp.get("condition"), plan["count"], plan["seed"])
        name = f.parent.name + ("L" if lost else "")
        ps = [p for p in sd.periods(a.work, name, a.start + a.n) if p.ordinal >= a.start]
    net = sd.Net()
    oracle = None if a.share is None else (a.share, a.tau)
    out = json.loads(Path(a.out).read_text())["periods"] if Path(a.out).exists() else []
    done = {r["ordinal"] for r in out}
    for p in ps:
        if p.ordinal in done:  # a restarted run carries on
            continue
        t0 = time.perf_counter()
        prob, track = net(sd.filled(p) if lost else p)
        r: dict[str, Any] = {"ordinal": p.ordinal, "minutes": float(p.t[-1]) / 60,
                             "true": p.spans.round(1).tolist(), "prob": prob.round(4).tolist(),
                             "own_track": sr.errors(track, p), "by": {}}  # fmt: skip
        for name, px in treatments(p.pb, oracle).items():
            sg = px[5]
            d: dict[str, Any] = {"sigma": float(sg) / p.sigma}
            if isinstance(sg, Noise) and sg.whitening is not None:
                d["share"], d["tau"] = sg.whitening.share, sg.whitening.tau
            held, _fit, post = history_reference(px, p.spans, p.kinds, sd.PRIORS["v3"])
            d["told"] = sr.errors(held, p)
            d["told_post"] = sr.errors(post.states, p)
            d["detect"] = detect(px, post.spans, p.kinds, post.theta) if len(p.spans) else []
            cands, path = search(px)
            d["cands"] = [sf.brief(sd.record(h), p) for h in cands]
            d["path"] = [sf.brief(sd.record(h), p) for h in path]
            d["fits"] = [
                sf.brief(sd.record(sd.refit(px, sd.net_spans(prob, q, len(p.t)), track,
                                            sd.PRIORS["v3"])), p)
                for q in sd.THRESHOLDS
            ]  # fmt: skip
            r["by"][name] = d
        out.append(r)
        print(p.ordinal, round(time.perf_counter() - t0, 1), flush=True)
        Path(a.out).write_text(json.dumps({"split": a.split, "periods": out}))


if __name__ == "__main__":
    main()
