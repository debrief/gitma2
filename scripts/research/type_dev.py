"""Motion by ship type (owner 2026-12-25): does telling the splitter's search the target's
type improve its track? Development readings on used real periods.

``shard``: for periods of one class (commercial classes from spec 052's validation days;
major and minor warships from the test third of the military-flagged vessels), the display's
search under each prior: today's (Annex B and the broadened one, pooled) and one per type
(``configs/real/types/<type>.json``). Candidates, elimination path and the network's fits are
stored with their scores and errors; ``read`` forms the systems offline:

* ``today``: the pooled Annex B and broadened priors;
* ``own``: the true type's prior; ``wrong``: each other type's;
* ``pool types``, ``pool all``: every type's candidates pooled with equal weight and no label
  (``all`` adds today's): a wider search, no operator;
* ``wide``: today's priors searched from three starts each as well (the control for pooling:
  more search, no new prior); ``today + <type>``: today's with one real-ship prior beside;
* ``label``: every type's candidates pooled, each scored with the log of its type's
  probability given the operator's label (``P_RIGHT`` on the labelled type, the rest shared
  equally), for a right label and for each wrong one.

    python scripts/research/type_dev.py shard --cls cargo --start 0 --n 5 --out <file.json>
    python scripts/research/type_dev.py read --shards <dir> --out experiments/<id>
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
from judge_fresh import paired_ratio
from type_prior_fit import extra_classes, fold_of

from tma2.timelate.hedge import elimination_path, pool
from tma2.timelate.prior import ManoeuvrePrior
from tma2.timelate.search import candidate_set, evidence_search

TYPES = ("cargo", "tanker", "fishing", "major-warship", "minor-warship")
COMMERCIAL = ("cargo", "tanker", "fishing")
ENGAGE = "configs/real/engage-052-val.json"
STRIDE = {"cargo": 2, "tanker": 2, "fishing": 1, "major-warship": 1, "minor-warship": 2}
SIM = "configs/split/fresh-413.json"  # simulated classes ``sim:<split>``: used seed 413
P_RIGHT, WEIGHT, MARGIN = 0.7, 0.2, 1.0


def priors() -> dict[str, Any]:
    out = dict(sd.PRIORS)  # v3 (Annex B) and broad: today's
    for k in TYPES:
        out[k] = ManoeuvrePrior.from_ranges(
            json.loads(Path(f"configs/real/types/{k}.json").read_text()), 3
        )
    return out


def track_periods(cls: str, start: int, n: int) -> list[tuple[int, Any]]:
    """[(ordinal within the class, TrackPeriod)]: every STRIDE-th period of the class."""
    from tma2.real import track
    from tma2.real.split import days

    if cls in COMMERCIAL:
        files = [(f, None) for f in days("validation", source="052")]
    else:
        files = [(f, extra_classes(f)) for f in sorted(Path("real/ais-warship").glob("2*.csv.gz"))]
    out: list[tuple[int, Any]] = []
    j, stride = 0, STRIDE[cls]
    for f, tag in files:
        for r in track.read_day(f):
            mmsi = r.key.split("/")[-1]
            if tag is None:
                if r.vclass != cls:
                    continue
            elif tag.get(mmsi) != cls or fold_of(mmsi) != "test":
                continue
            st = track.starts(r)
            mine = {t for i, t in enumerate(st)
                    if (j + i) % stride == 0 and start <= (j + i) // stride < start + n}  # fmt: skip
            if mine:
                ps, _ = track.periods(r, only=mine)
                out += [((j + st.index(p.t0)) // stride, p) for p in ps]
            j += len(st)
            if j >= (start + n) * stride:
                return out
    return out


def search(px: Any, prior_set: dict[str, Any], top: int = 1) -> tuple[list[Any], list[Any]]:
    """``split_dev.search`` under the given priors (pooled), from ``top`` starts each."""
    sets = []
    for key, prior in prior_set.items():
        seen: list[Any] = []
        for th in sd.starts(px, prior, top):
            seen += evidence_search(px, th, sd.NONE, prior, sd.MOST, sd.STEPS)[1]
        sets.append([(h, key) for h, _p in candidate_set(seen, top=sd.TOP)])
    c = pool(sets, sd.TOP)
    return [h for h, _ in c], elimination_path(px, c[0][0], prior_set[c[0][1]])


def real_ps(cls: str, start: int, n: int) -> list[Any]:
    from tma2.real import engage
    from tma2.real.split import MAX_DERIVED
    from tma2.timelate.periods import Period

    ecfg = json.loads(Path(ENGAGE).read_text())
    R = json.loads(Path("configs/real/real-ranges.json").read_text())
    out = []
    for ordinal, tp in track_periods(cls, start, n):
        e = engage.engage(tp, ordinal, int(ecfg["seed"]), ecfg, R)[0]
        if len(e.meta["manoeuvres"]) <= MAX_DERIVED:
            out.append(
                sf.as_p(Period(ordinal, e.meta, e.own, e.tgt, e.obs, 0, e.samples, e.dt), False)
            )
    return out


def sim_ps(split: str, start: int, n: int, work: Path) -> list[Any]:
    """Periods of a split of spec 055's second check (used seed 413)."""
    plan = json.loads(Path(SIM).read_text())
    sp = plan["splits"][split]
    work.mkdir(parents=True, exist_ok=True)
    f = sf.pack(work, sp["ranges"], sp.get("condition"), plan["count"], plan["seed"])
    name = f.parent.name + ("L" if sp["bearing_loss"] else "")
    return [p for p in sd.periods(str(work), name, start + n) if p.ordinal >= start]


def shard(a: argparse.Namespace) -> None:
    split_fast.patch()
    P, net = priors(), sd.Net()
    sets = {"today": {k: P[k] for k in ("v3", "broad")}, **{k: {k: P[k]} for k in TYPES}}
    done = json.loads(Path(a.out).read_text())["periods"] if Path(a.out).exists() else []
    seen = {r["ordinal"] for r in done}
    sim = a.cls.startswith("sim:")
    work = Path(a.out).parent / "work"
    ps = sim_ps(a.cls[4:], a.start, a.n, work) if sim else real_ps(a.cls, a.start, a.n)
    for p in ps:
        ordinal = p.ordinal
        if ordinal in seen:
            continue
        t0 = time.perf_counter()
        px = sd.prepared(p.pb)
        prob, track = net(sd.filled(p) if not bool(np.all(p.valid)) else p)
        r: dict[str, Any] = {"ordinal": ordinal, "cls": a.cls, "minutes": float(p.t[-1]) / 60,
                             "true": p.spans.round(1).tolist(), "prob": prob.round(4).tolist(),
                             "by": {}}  # fmt: skip
        for name, ps in sets.items():
            cands, path = search(px, ps)
            first = next(iter(ps.values()))
            fits = [sd.refit(px, sd.net_spans(prob, q, len(p.t)), track, first)
                    for q in sd.THRESHOLDS]  # fmt: skip
            r["by"][name] = {k: [sf.brief(sd.record(h), p) for h in hs]
                             for k, hs in (("cands", cands), ("path", path), ("fits", fits))}  # fmt: skip
        # the control for pooling: today's priors searched from three starts each
        cands, path = search(px, sets["today"], 3)
        r["by"]["wide"] = {"cands": [sf.brief(sd.record(h), p) for h in cands],
                           "path": [sf.brief(sd.record(h), p) for h in path], "fits": []}  # fmt: skip
        done.append(r)
        print(ordinal, round(time.perf_counter() - t0, 1), flush=True)
        Path(a.out).write_text(json.dumps({"cls": a.cls, "periods": done}))
    Path(a.out).write_text(json.dumps({"cls": a.cls, "periods": done}))


def pick(r: dict[str, Any], weights: dict[str, float]) -> dict[str, Any]:
    """The display's choice among the named priors' histories, each scored with the log of its
    prior's weight."""
    prob, hs = np.array(r["prob"]), []
    for k, w in weights.items():
        d = r["by"][k]
        hs += [
            {**h, "evq": h["evq"] + float(np.log(w))} for h in d["cands"] + d["path"] + d["fits"]
        ]
    return sf.best(hs, prob, WEIGHT, MARGIN)


def label_weights(label: str) -> dict[str, float]:
    rest = (1.0 - P_RIGHT) / (len(TYPES) - 1)
    return {k: (P_RIGHT if k == label else rest) for k in TYPES}


def read(a: argparse.Namespace) -> None:
    data: dict[str, list[dict[str, Any]]] = {}
    for f in sorted(Path(a.shards).glob("*.json")):
        z = json.loads(f.read_text())
        if "cls" in z:
            data.setdefault(z["cls"], []).extend(z["periods"])
    res: dict[str, Any] = {}
    lines = ["# Motion by ship type: the search told the target's type (development)", ""]
    for cls, rs in data.items():
        sysm: dict[str, list[dict[str, Any]]] = {"today": []}
        for r in rs:
            sysm["today"].append(pick(r, {"today": 1.0}))
            if "wide" in r["by"]:
                sysm.setdefault("wide", []).append(pick(r, {"today": 1.0, "wide": 1.0}))
            sysm.setdefault("pool types", []).append(pick(r, dict.fromkeys(TYPES, 1.0)))
            sysm.setdefault("pool all", []).append(pick(r, dict.fromkeys(("today", *TYPES), 1.0)))
            for k in COMMERCIAL:  # today's with one real-ship prior beside
                sysm.setdefault(f"today + {k}", []).append(pick(r, {"today": 1.0, k: 1.0}))
            if cls not in TYPES:
                continue
            sysm.setdefault("own", []).append(pick(r, {cls: 1.0}))
            sysm.setdefault("label right", []).append(pick(r, label_weights(cls)))
            for k in TYPES:
                if k != cls:
                    sysm.setdefault(f"told {k}", []).append(pick(r, {k: 1.0}))
                    sysm.setdefault(f"label {k}", []).append(pick(r, label_weights(k)))
        err = {k: np.array([h["err"] for h in v]) for k, v in sysm.items()}
        out: dict[str, Any] = {"periods": len(rs), "systems": {}}
        lines += [f"## {cls}: {len(rs)} periods", "",
                  "| system | range % | course ° | speed m/s | found | invented | periods given a turn | "
                  "today ÷ system, range | median | better / 2x better / 2x worse | course | speed |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
        true = sum(len(r["true"]) for r in rs)
        for k, v in sysm.items():
            found = sum(
                len(sr.pairs(h["spans"], r["true"], 120.0)) for h, r in zip(v, rs, strict=True)
            )
            inv = sum(len(h["spans"]) for h in v) - found
            given = float(np.mean([bool(len(h["spans"])) for h in v]))
            pr = {q: paired_ratio(err["today"][:, j], err[k][:, j])
                  for j, q in enumerate(("range", "course", "speed"))}  # fmt: skip
            med = np.median(err[k], axis=0)
            out["systems"][k] = {"median": med.tolist(), "found": found, "true": true,
                                 "invented": inv, "given_a_turn": given, "today_over": pr}  # fmt: skip
            g = pr["range"]
            lines.append(
                f"| {k} | {100 * med[0]:.1f} | {med[1]:.1f} | {med[2]:.2f} | {found} of {true} | "
                f"{inv} | {given:.2f} | {g['ratio']:.2f} [{g['lo']:.3f}, {g['hi']:.3f}] | "
                f"{g['median_unit_ratio']:.2f} | {g['share_better']:.2f} / "
                f"{g['share_2x_better']:.2f} / {g['share_2x_worse']:.2f} | "
                f"{pr['course']['ratio']:.2f} [{pr['course']['lo']:.2f}, {pr['course']['hi']:.2f}] | "
                f"{pr['speed']['ratio']:.2f} [{pr['speed']['lo']:.2f}, {pr['speed']['hi']:.2f}] |"
            )
        lines.append("")
        res[cls] = out
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "summary.json").write_text(json.dumps(res, indent=1))
    (o / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("shard")
    s.add_argument("--cls", required=True)
    s.add_argument("--start", type=int, default=0)
    s.add_argument("--n", type=int, default=5)
    s.add_argument("--out", required=True)
    r = sub.add_parser("read")
    r.add_argument("--shards", required=True)
    r.add_argument("--out", required=True)
    a = ap.parse_args()
    (shard if a.cmd == "shard" else read)(a)


if __name__ == "__main__":
    main()
