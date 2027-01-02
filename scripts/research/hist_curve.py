"""Free check before a multi-period model (2027-01-01): what does more history buy today?

    PYTHONPATH=src:scripts/research python scripts/research/hist_curve.py run <plan> <split> \\
        <start> <n> <work> <checkpoint> <config.json> <out.json> [--search]
    PYTHONPATH=src:scripts/research python scripts/research/hist_curve.py read <out.json>...

For each whole two-hour engagement of a used split, the systems are given only the last H
minutes of bearings (H = 30, 60, 90, 120; a period of that length, which the model met in
training: periods are cut to any length from 20 minutes up) and scored on the same rows every
time: the last 30 minutes. The curve of error against H says whether history has stopped paying
by two hours, which is the longest period the model can read. Systems: the AIS model retrained
with lost bearings (its own track) and, with ``--search``, the evidence search behind the fan
display (its first candidate). ``read`` gives paired ratios (error at H ÷ error at the longest history,
geometric mean over engagements, bootstrap over engagements) and medians.

Development on used data; nothing registered, no fresh seed.
"""

from __future__ import annotations

import dataclasses
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

# HIST=30,60,90 for the generated targets, whose engagements last 40 to 120 minutes: those of 90
# minutes or more are used, cut to their last 90
HIST_MIN = tuple(int(x) for x in os.environ.get("HIST", "30,60,90,120").split(","))
LONGEST = HIST_MIN[-1]
SCORED_ROWS = 360  # the last 30 minutes at 5 s
MAX_ROWS = LONGEST * 12


def crop(p: Any, rows: int) -> Any:
    """The last ``rows`` rows of a script period, as a period of its own."""
    a = len(p.t) - rows
    t0 = float(p.t[a])
    end = float(p.t[-1]) - t0

    def clip(x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, float).reshape(-1, 2) - t0
        keep = x[:, 1] > 0
        return np.clip(x, 0.0, end), keep

    sp, ks = clip(p.spans)
    tn, kt = clip(p.own_turns)
    return dataclasses.replace(
        p, t=p.t[a:] - t0, own=p.own[a:], tgt=p.tgt[a:], z=p.z[a:], valid=p.valid[a:],
        spans=sp[ks], kinds=np.asarray(p.kinds).reshape(-1, 2)[ks], own_turns=tn[kt],
    )  # fmt: skip


def err(st: np.ndarray, p: Any) -> list[float]:
    """Median |ln range ratio|, course error (degrees), speed error (m/s) on the scored rows."""
    s, own, tgt = st[-SCORED_ROWS:], p.own[-SCORED_ROWS:], p.tgt[-SCORED_ROWS:]
    r, rt = (np.hypot(x[:, 0] - own[:, 0], x[:, 1] - own[:, 1]) for x in (s, tgt))
    c, ct = (np.arctan2(x[:, 2], x[:, 3]) for x in (s, tgt))
    v, vt = (np.hypot(x[:, 2], x[:, 3]) for x in (s, tgt))
    return [
        float(np.median(np.abs(np.log(np.maximum(r, 1) / rt)))),
        float(np.degrees(np.median(np.abs(np.angle(np.exp(1j * (c - ct))))))),
        float(np.median(np.abs(v - vt))),
    ]


def run(argv: list[str]) -> None:
    import fan_model as fm
    import ghost_common
    import split_dev as sd
    import split_fast
    import split_fresh as sf

    from tma2.regress.frame import L_UNIT
    from tma2.regress.model import RegressorConfig
    from tma2.regress.predict import load_model

    search = "--search" in argv
    plan_file, split, start, n, work, ckpt, config, out = [a for a in argv if a != "--search"]
    plan = json.loads(Path(plan_file).read_text())
    sp = plan["splits"][split]
    lost = bool(sp["bearing_loss"])
    raw = json.loads(Path(config).read_text())
    known = {f.name for f in dataclasses.fields(RegressorConfig)}
    model = load_model(
        RegressorConfig(**{k: v for k, v in raw.get("config", raw).items() if k in known}),
        Path(ckpt),
    )
    if "real" in sp:
        ps = [p for p, _ in sf.real_periods(sp["real"], sp["ranges"], int(start), int(n), lost)]
    else:
        ghost_common._cut = lambda seed, samples, dt: (0, samples)  # whole engagements
        pk = sf.pack(Path(work), sp["ranges"], sp.get("condition"), plan["count"], plan["seed"])
        name = pk.parent.name + ("L" if lost else "")
        ps = [p for p in sd.periods(work, name, int(start) + int(n)) if p.ordinal >= int(start)]
    if search:
        split_fast.patch()
    res: dict[str, Any] = {}
    for p in ps:
        if len(p.t) < MAX_ROWS:
            continue
        p = crop(p, MAX_ROWS)
        rng = np.hypot(p.tgt[:, 0] - p.own[:, 0], p.tgt[:, 1] - p.own[:, 1])
        r: dict[str, Any] = {
            "range_m": float(np.median(rng[-SCORED_ROWS:])),
            "turns": {}, "model": {}, "sd": {}, "cover": {}, "search": {}, "took": {},
        }  # fmt: skip
        hists: tuple[Any, ...] = HIST_MIN
        if os.environ.get("GAP"):
            # GAP=1: two 30-minute periods with the bearings between them lost (the first and
            # the last half hour, read as one period with a gap); GAP=2: three periods of 25
            # minutes with two equal gaps between them
            hists = ("gap",) if os.environ["GAP"] == "1" else ("gap3",)
        for h in hists:
            if h == "gap":
                mid = (p.t >= 1800.0) & (p.t < p.t[-1] - 1800.0)
                q = dataclasses.replace(p, valid=p.valid & ~mid)
            elif h == "gap3":
                end, g = float(p.t[-1]), (float(p.t[-1]) - 4500.0) / 2
                mid = ((p.t >= 1500.0) & (p.t < 1500.0 + g)) | (
                    (p.t >= 3000.0 + g) & (p.t < end - 1500.0)
                )
                q = dataclasses.replace(p, valid=p.valid & ~mid)
            else:
                q = crop(p, h * 12)
            r["turns"][h] = int(len(q.own_turns))
            trk, ln, s, _vm, m = fm.stated(model, q)
            assert m == len(q.t)
            r["model"][h] = err(trk, q)
            true = np.log(np.hypot(q.tgt[:, 0] - q.own[:, 0], q.tgt[:, 1] - q.own[:, 1]) / L_UNIT)
            z = (true[-SCORED_ROWS:] - ln[-SCORED_ROWS:]) / s[-SCORED_ROWS:, 0]
            r["cover"][h] = float(np.mean(np.abs(z) <= 1.6448536269514722))
            r["sd"][h] = float(np.median(s[-SCORED_ROWS:, 0]))
            if search:
                t0 = time.perf_counter()
                cands, _path = sd.search(q.pb, "control")
                r["took"][h] = time.perf_counter() - t0
                r["search"][h] = err(sd.record(cands[0])["states"].astype(np.float64), q)
        res[f"{split}-{p.ordinal}"] = r
        print(split, p.ordinal, {h: round(r["model"][h][0], 4) for h in hists},
              {h: round(v[0], 4) for h, v in r["search"].items()}, flush=True)  # fmt: skip
        Path(out).write_text(json.dumps(res))


def gm(x: np.ndarray, rng: np.random.Generator, draws: int = 2000) -> tuple[float, float, float]:
    lx = np.log(x)
    b = np.array([lx[rng.integers(0, len(lx), len(lx))].mean() for _ in range(draws)])
    return (
        float(np.exp(lx.mean())),
        float(np.exp(np.percentile(b, 2.5))),
        float(np.exp(np.percentile(b, 97.5))),
    )


def table(rows: list[dict[str, Any]], title: str) -> None:
    rng = np.random.default_rng(1)
    print(f"\n### {title} ({len(rows)} engagements)\n")
    print("| system, quantity | " + " | ".join(f"{h} min" for h in HIST_MIN) + " |")
    print("|---|" + "---|" * len(HIST_MIN))
    for sysname in ("model", "search"):
        if not rows or not rows[0][sysname]:
            continue
        for qi, qn in enumerate(("range", "course", "speed")):
            e = {h: np.array([r[sysname][str(h)][qi] for r in rows]) for h in HIST_MIN}
            med = " | ".join(f"{np.median(e[h]):.3f}" for h in HIST_MIN)
            print(f"| {sysname}, median {qn} error | {med} |")
            cells = []
            for h in HIST_MIN:
                if h == LONGEST:
                    cells.append("1")
                    continue
                g, lo, hi = gm(np.maximum(e[h], 1e-6) / np.maximum(e[LONGEST], 1e-6), rng)
                cells.append(f"{g:.2f} [{lo:.2f}, {hi:.2f}]")
            print(f"| {sysname}, {qn}: error ÷ error at the longest | " + " | ".join(cells) + " |")
    t = " | ".join(f"{np.mean([r['turns'][str(h)] for r in rows]):.1f}" for h in HIST_MIN)
    print(f"| ownship turns in the history, mean | {t} |")
    s = " | ".join(f"{np.median([r['sd'][str(h)] for r in rows]):.3f}" for h in HIST_MIN)
    print(f"| model's stated sd of ln range, median | {s} |")


def gaps(curve: list[str], gap: list[str]) -> None:
    """Two half-hour periods joined across the gap, against the last one alone and against
    every bearing: error ratios on the last 30 minutes, geometric mean over engagements."""
    a = {k: r for f in curve for k, r in json.loads(Path(f).read_text()).items()}
    g = {k: r for f in gap for k, r in json.loads(Path(f).read_text()).items()}
    rng = np.random.default_rng(1)
    for split in sorted({k.rsplit("-", 1)[0] for k in g}):
        ks = [k for k in g if k.rsplit("-", 1)[0] == split and k in a]
        print(f"\n### {split} ({len(ks)} engagements)\n")
        print("| system | alone | joined across the gap | every bearing | alone ÷ joined |"
              " joined ÷ every bearing |")  # fmt: skip
        print("|---|---|---|---|---|---|")
        for name in ("model", "search"):
            al = np.array([a[k][name]["30"][0] for k in ks])
            jo = np.array([g[k][name]["gap"][0] for k in ks])
            fu = np.array([a[k][name][str(LONGEST)][0] for k in ks])
            r1 = gm(np.maximum(al, 1e-6) / np.maximum(jo, 1e-6), rng)
            r2 = gm(np.maximum(jo, 1e-6) / np.maximum(fu, 1e-6), rng)
            print(f"| {name}, range | {np.median(al):.3f} | {np.median(jo):.3f} | "
                  f"{np.median(fu):.3f} | {r1[0]:.2f} [{r1[1]:.2f}, {r1[2]:.2f}] | "
                  f"{r2[0]:.2f} [{r2[1]:.2f}, {r2[2]:.2f}] |")  # fmt: skip
        ms = np.array([g[k]["search"]["gap"][0] for k in ks]) / np.maximum(
            np.array([g[k]["model"]["gap"][0] for k in ks]), 1e-6)  # fmt: skip
        r3 = gm(np.maximum(ms, 1e-6), rng)
        print(f"\nJoined: search ÷ model {r3[0]:.2f} [{r3[1]:.2f}, {r3[2]:.2f}]")


def read(files: list[str]) -> None:
    by: dict[str, list[dict[str, Any]]] = {}
    for f in files:
        for k, r in json.loads(Path(f).read_text()).items():
            by.setdefault(k.rsplit("-", 1)[0], []).append(r)
    for split, rows in by.items():
        table(rows, split)
        few = [r for r in rows if r["turns"]["60"] <= 1]
        if 10 <= len(few) < len(rows):
            table(few, f"{split}, at most one ownship turn in the last hour")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(sys.argv[2:])
    elif sys.argv[1] == "gaps":
        i = sys.argv.index("--gap")
        gaps(sys.argv[2:i], sys.argv[i + 1 :])
    else:
        read(sys.argv[2:])
