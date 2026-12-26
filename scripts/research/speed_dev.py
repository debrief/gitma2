"""A speed hint for the target (as from blade-rate analysis) and the leg splitter: development.

Owner 2026-12-26: "what if we can suggest the speed of the contact (via acoustic analysis
tools)?" For a run of periods of one split of a spec 055 plan (used seed), the display's
splitter and the fit told the true turns under each treatment:

* ``none``: bearings only (today);
* ``s05``, ``s10``, ``s20``, ``s40``: a hint of the target's speed at the period's start, wrong
  by a factor exp(sd × g), g one standard normal draw per period shared by the levels, and
  stated with that sd;
* ``s10r``: ``s10`` and the ratio of the speed at the period's end to that at its start, to 2%
  (a blade-rate change is a clean cue even where the turns-per-knot figure is not);
* ``s05r``: the same with ``s05`` (the owner's figure, 2026-12-26: within 5% when available);
* ``bad``: a hint 30% out (high or low by the sign of g) stated as good to 10%.

The hint is one more measurement: a Gaussian residual on the log of the starting speed, added
to the posterior fit, the Laplace Hessian and the evidence of every history through the same
three hooks spec 030's carried prior used. No registered code is edited.

``speed_read.py`` forms the tables. Development only: used seeds, nothing registered.

    python scripts/research/speed_dev.py --plan configs/split/fresh-413.json --split man2L \\
        --start 0 --n 10 --work <dir> --out <file.json>
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import split_dev as sd
import split_fast
import split_read as sr

from tma2.timelate import prior as prior_mod
from tma2.timelate.hedge import elimination_path, pool
from tma2.timelate.prior import ManoeuvrePrior
from tma2.timelate.retest import Problem
from tma2.timelate.run import history_reference
from tma2.timelate.search import candidate_set, evidence_search

HELDOUT = "configs/man2-heldout.json"
LEVELS = {"s05": 0.05, "s10": 0.10, "s20": 0.20, "s40": 0.40}
RATIO_SD, BAD = 0.02, 0.30
DRAW_STREAM = 20261226


@dataclass(frozen=True)
class HintPrior(ManoeuvrePrior):
    """A manoeuvre prior with a speed hint: ``hint`` m/s at the start, good to ``hint_sd`` in
    log; ``ratio`` the end ÷ start speed, good to ``ratio_sd`` in log (0: not given)."""

    hint: float = 1.0
    hint_sd: float = 1.0
    ratio: float = 1.0
    ratio_sd: float = 0.0


def with_hint(base: ManoeuvrePrior, **kw: float) -> HintPrior:
    fields = {f.name: getattr(base, f.name) for f in dataclasses.fields(ManoeuvrePrior)}
    return HintPrior(**fields, **kw)


def _hint_residuals(p: HintPrior, theta: np.ndarray, kinds: np.ndarray) -> np.ndarray:
    s0 = max(float(theta[3]), 0.05)
    out = [(math.log(s0) - math.log(p.hint)) / p.hint_sd]
    if p.ratio_sd > 0:
        dv = theta[5::2][: kinds.shape[0]]
        s1 = max(s0 + float(np.sum(dv[kinds[:, 1]])) if kinds.shape[0] else s0, 0.05)
        out.append((math.log(s1 / s0) - math.log(p.ratio)) / p.ratio_sd)
    return np.array(out)


_ORIG = {"prior_residuals": prior_mod.prior_residuals, "log_prior": prior_mod.log_prior}


def _prior_residuals(p: Any, theta: np.ndarray, spans: np.ndarray, kinds: np.ndarray) -> np.ndarray:
    out: np.ndarray = _ORIG["prior_residuals"](p, theta, spans, kinds)
    if isinstance(p, HintPrior):
        out = np.concatenate([out, _hint_residuals(p, theta, kinds)])
    return out


def _log_prior(p: Any, theta: np.ndarray, spans: np.ndarray, kinds: np.ndarray, t_end: float,
               range0: float) -> dict[str, float]:  # fmt: skip
    out: dict[str, float] = dict(_ORIG["log_prior"](p, theta, spans, kinds, t_end, range0))
    if isinstance(p, HintPrior):  # the measurement's log likelihood (its constant is common)
        r = _hint_residuals(p, theta, kinds)
        out["hint"] = -0.5 * float(r @ r)
    return out


def patch() -> None:
    split_fast.patch()
    prior_mod.prior_residuals = _prior_residuals  # type: ignore[assignment]
    prior_mod.log_prior = _log_prior  # type: ignore[assignment]


def pack(work: Path, ranges: str, cond: str | None, count: int, seed: int) -> Path:
    """``judge_step0.pack`` (repeated here so this script runs where torch is not installed)."""
    out = work / f"{Path(ranges).stem}-{cond or 'off'}-{seed}"
    if not (out / "train.f32pack").exists():
        cmd = [sys.executable, "-m", "tma2.cli.generate", "--seed", str(seed), "--count",
               str(count), "--ranges", ranges, "--heldout-ranges", HELDOUT, "--format",
               "f32pack", "--out", str(out), "--allow-dirty"]  # fmt: skip
        if cond:
            cmd += ["--mismatch", f"configs/gateh/conditions.json#{cond}"]
        subprocess.run(cmd, check=True)
    return out / "train.f32pack"


def treatments(p: Any) -> dict[str, dict[str, ManoeuvrePrior]]:
    """Per treatment, the two priors the search pools, each with that treatment's hint."""
    g, g2 = np.random.default_rng([DRAW_STREAM, p.ordinal]).normal(size=2)
    v = np.hypot(p.tgt[:, 2], p.tgt[:, 3])
    s0, s1 = float(v[0]), float(v[-1])
    kw: dict[str, dict[str, float]] = {
        k: {"hint": s0 * math.exp(sd_ * g), "hint_sd": sd_} for k, sd_ in LEVELS.items()
    }
    kw["s10r"] = {**kw["s10"], "ratio": s1 / s0 * math.exp(RATIO_SD * g2), "ratio_sd": RATIO_SD}
    kw["s05r"] = {**kw["s05"], "ratio": kw["s10r"]["ratio"], "ratio_sd": RATIO_SD}
    kw["bad"] = {"hint": s0 * math.exp(math.copysign(BAD, g)), "hint_sd": 0.10}
    out: dict[str, dict[str, ManoeuvrePrior]] = {"none": dict(sd.PRIORS)}
    for k, w in kw.items():
        out[k] = {name: with_hint(base, **w) for name, base in sd.PRIORS.items()}
    return out


def search(px: Problem, priors: dict[str, ManoeuvrePrior]) -> tuple[list[Any], list[Any]]:
    """``split_dev.search`` with the given priors."""
    sets = []
    for key, prior in priors.items():
        seen: list[Any] = []
        for th in sd.starts(px, prior, 1):
            seen += evidence_search(px, th, sd.NONE, prior, sd.MOST, sd.STEPS)[1]
        sets.append([(h, key) for h, _p in candidate_set(seen, top=sd.TOP)])
    c = pool(sets, sd.TOP)
    return [h for h, _ in c], elimination_path(px, c[0][0], priors[c[0][1]])


def brief(h: dict[str, Any], p: Any) -> dict[str, Any]:
    return {"spans": np.asarray(h["spans"]).round(1).tolist(), "evq": float(h["evq"]),
            "err": sr.errors(h["states"].astype(np.float64), p)}  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    for k in ("plan", "split", "work", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    patch()
    plan = json.loads(Path(a.plan).read_text())
    sp = plan["splits"][a.split]
    lost = bool(sp["bearing_loss"])
    if "real" in sp:  # real AIS targets (the derived turns stand in for the truth)
        import split_fresh as sf

        ps = [p for p, _ in sf.real_periods(sp["real"], sp["ranges"], a.start, a.n, lost)]
    else:
        f = pack(Path(a.work), sp["ranges"], sp.get("condition"), plan["count"], plan["seed"])
        name = f.parent.name + ("L" if lost else "")
        ps = [p for p in sd.periods(a.work, name, a.start + a.n) if p.ordinal >= a.start]
    net = sd.Net()
    only = (set(a.only.split(",")) - {""}) or set(plan.get("treatments", []))
    out = json.loads(Path(a.out).read_text())["periods"] if Path(a.out).exists() else []
    done = {r["ordinal"] for r in out}
    for p in ps:
        if p.ordinal in done:  # a restarted run carries on
            continue
        t0 = time.perf_counter()
        prob, track = net(sd.filled(p) if lost else p)
        px = sd.prepared(p.pb)
        v = np.hypot(p.tgt[:, 2], p.tgt[:, 3])
        r: dict[str, Any] = {"ordinal": p.ordinal, "minutes": float(p.t[-1]) / 60,
                             "true": p.spans.round(1).tolist(), "prob": prob.round(4).tolist(),
                             "kinds": p.kinds.tolist(), "own_turns": len(p.own_turns),
                             "speed": [float(v[0]), float(v[-1])],
                             "range": float(np.hypot(*(p.tgt[0, :2] - p.own[0, :2]))),
                             "by": {}}  # fmt: skip
        for tname, priors in treatments(p).items():
            if only and tname not in only:
                continue
            pr = priors["v3"]
            d: dict[str, Any] = {"hint": getattr(pr, "hint", None)}
            _held, _fit, post = history_reference(px, p.spans, p.kinds, pr)
            d["told_post"] = sr.errors(post.states, p)
            cands, path = search(px, priors)
            d["cands"] = [brief(sd.record(h), p) for h in cands]
            d["path"] = [brief(sd.record(h), p) for h in path]
            d["fits"] = [
                brief(sd.record(sd.refit(px, sd.net_spans(prob, q, len(p.t)), track, pr)), p)
                for q in sd.THRESHOLDS
            ]
            r["by"][tname] = d
        out.append(r)
        print(p.ordinal, round(time.perf_counter() - t0, 1), flush=True)
        Path(a.out).write_text(json.dumps({"split": a.split, "periods": out}))


if __name__ == "__main__":
    main()
