"""Spec 055: the leg splitters on fresh periods, the standing control included.

``shard`` (CI, needs torch and node): for a run of periods of one split, every system from the
bearings alone:

* ``joined``: the demonstrator's joined-legs splitter (``split_joined.mjs``);
* ``ctl``: the standing time-late control (``timelate.carry.solve_ctl``), its start from C″ and
  its start from nothing both included;
* the search of research note 21 (``split_dev.search``, one start bounded by the prior): its
  candidates and elimination path;
* per network in the plan: its manoeuvre probability, and arc fits at its turns;
* a solve told the true turns, on the same bearings.

Candidates are stored with their evidence and errors, so ``read`` forms the systems offline:
``search`` (declared as ``ctl`` declares: down the elimination path until one manoeuvre less
costs a margin of 1, quiet probability 0.01), the same pool's history of most evidence, and,
per network, ``search+<name>`` (the network's arc fits join the candidates, and a history's score is its evidence plus
``weight`` x the network's log-likelihood of it). ``read`` applies the plan's rules.

    python scripts/research/split_fresh.py shard --plan configs/split/<plan>.json --split man2L \\
        --start 0 --n 5 --work <dir> --out <file.json>
    python scripts/research/split_fresh.py read --plan ... --shards <dir> --out experiments/<id>
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import split_dev as sd
import split_fast
import split_read as sr
from judge_fresh import pack, paired_ratio

FLOOR, CEILING = 1e-3, 5.0  # |log range ratio| of a period, clipped as research note 21 did


class TorchNet(sd.Net):
    """A checkpoint read by ``split_dev.Net``'s own feature code."""

    def __init__(self, config: dict[str, Any], weights: Path) -> None:
        from tma2.regress.model import RegressorConfig
        from tma2.regress.period_predict import run_model
        from tma2.regress.predict import load_model

        model = load_model(RegressorConfig(**config), weights)

        class Session:
            def run(self, _names: None, x: dict[str, np.ndarray]) -> tuple[np.ndarray, ...]:
                return run_model(model, x["features"], x["mask"])

        self.ses = Session()


def fetch(net: dict[str, Any], work: Path) -> Path:
    """The network's weights from its results branch, checked against the plan's digest."""
    out = work / f"{net['sha256']}.safetensors"
    if not out.exists():
        import fcntl

        # shards of one job share a checkout: one fetch at a time (FETCH_HEAD is shared too)
        with open(Path(tempfile.gettempdir()) / "split-fresh-fetch.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            subprocess.run(
                ["git", "fetch", "-q", "--depth", "1", "origin", net["branch"]], check=True
            )
            raw = subprocess.run(
                ["git", "show", f"FETCH_HEAD:{net['dir']}/checkpoint.safetensors"],
                check=True, capture_output=True,
            ).stdout  # fmt: skip
        if hashlib.sha256(raw).hexdigest() != net["sha256"]:
            raise SystemExit(f"{net['branch']}: weights are not the plan's")
        out.write_bytes(raw)
    return out


def network(net: dict[str, Any], work: Path) -> sd.Net:
    if "onnx" in net:
        if hashlib.sha256(Path(net["onnx"]).read_bytes()).hexdigest() != net["sha256"]:
            raise SystemExit(f"{net['onnx']}: not the plan's file")
        return sd.Net()
    return TorchNet(json.loads(Path(net["config"]).read_text())["config"], fetch(net, work))


def control(p: Any, q: Any, settings: dict[str, Any], c: tuple[Any, Any]) -> tuple | None:
    """``ctl`` on this period (``q``, the package's own cut of it): C″ solved on the same
    bearings, then ``solve_ctl``."""
    from tma2.timelate.carry import solve_ctl
    from tma2.timelate.systems import solve_systems

    a, b = q.first, q.first + q.rows
    obs = q.obs.copy()
    assert np.array_equal(obs[a:b, 1][p.valid], p.z[p.valid])
    obs[a:b, 2] = p.valid
    obs[a:b, 1] = np.where(p.valid, p.z, 0.0)
    cc = solve_systems([dataclasses.replace(q, obs=obs)], ["c2-end-nofade"], *c)["c2-end-nofade"][0]
    spc = np.array([[p.t[max(i - 1, 0)], p.t[j]] for i, j in cc.transitions if j > i], float)
    return solve_ctl(p.pb, sd.PRIORS, cc.states, spc.reshape(-1, 2), settings)


def real_periods(cfg: dict[str, Any], ranges: str, start: int, n: int, lost: bool) -> list[tuple]:
    """[(P, Period)] of real AIS targets (spec 049's engagements: whole two hours, the derived
    manoeuvre table as "true" turns, which misses slow and small ones)."""
    from tma2.real.split import periods as build

    ecfg = json.loads(Path(cfg["engage"]).read_text())
    qs = build(cfg["split"], cfg["kind"], start, n, ecfg, json.loads(Path(ranges).read_text()),
               int(cfg.get("stride", 1)), str(cfg.get("source", "049")), cfg.get("bank"),
               cfg.get("twin_ranges"))  # fmt: skip
    return [(as_p(whole, lost), whole) for whole in qs]


def as_p(whole: Any, lost: bool) -> Any:
    """A script period (``ghost_common.P``) of a real engagement's period."""
    # the learned model reads at most 1,440 rows: the last of the 1,441 is left out
    n = min(whole.rows, 1440)
    q = dataclasses.replace(whole, own=whole.own[:n], tgt=whole.tgt[:n], obs=whole.obs[:n],
                            rows=n)  # fmt: skip
    t = q.own[:, 0].astype(np.float64) - float(q.own[0, 0])
    sp = [[t[max(m["start_index"] - 1, 0)], t[m["end_index"]]] for m in q.spans()
          if m["end_index"] > m["start_index"]]  # fmt: skip
    kd = [[m["kind"] in ("course", "both"), m["kind"] in ("speed", "both")] for m in q.spans()
          if m["end_index"] > m["start_index"]]  # fmt: skip
    turns = np.array([[t[max(i - 1, 0)], t[j]] for i, j in q.ownship_turns()], float)
    valid = q.obs[:, 2] != 0
    if lost:
        for i, j in turns.reshape(-1, 2):
            valid = valid & ~((t >= i) & (t <= j + sd.LOSS_S))
    return sd.ghost_common.P(
        q.ordinal, q.meta, t, sd.ghost_common._xyv(q.own), sd.ghost_common._xyv(q.tgt),
        q.obs[:, 1].astype(np.float64), valid,
        float(q.meta["parameters"]["noise_sigma_rad"]),
        np.array(sp, float).reshape(-1, 2), np.array(kd, bool).reshape(-1, 2),
        turns.reshape(-1, 2),
    )  # fmt: skip


def page(ps: list[Any], lost: bool, work: Path) -> dict[int, dict[str, Any]]:
    """The page's own code (``evidence.js`` and the fan's bands) on the same periods."""
    cases, rows = work / "cases.json", work / "page.json"
    cases.write_text(json.dumps({"cases": [
        {"id": str(p.ordinal), "lost": lost, "sigma": p.sigma, "ox": p.own[:, 0].tolist(),
         "oy": p.own[:, 1].tolist(), "z": np.where(p.valid, p.z, 0).tolist(),
         "valid": p.valid.astype(int).tolist(), "true": p.spans.tolist(), "tgt": p.tgt.tolist(),
         "noise": np.random.default_rng(p.ordinal).normal(0, p.sigma, len(p.t)).tolist()}
        for p in ps if len(p.t) <= 1440]}))  # fmt: skip
    subprocess.run(["node", "scripts/research/fan_bands.mjs", "run", str(cases), str(rows)],
                   check=True)  # fmt: skip
    return {int(x["id"]): x for x in json.loads(rows.read_text())} if rows.exists() else {}


def brief(h: dict[str, Any], p: Any) -> dict[str, Any]:
    return {"spans": np.asarray(h["spans"]).round(1).tolist(), "evq": float(h["evq"]),
            "err": sr.errors(h["states"].astype(np.float64), p)}  # fmt: skip


def shard(a: argparse.Namespace) -> None:
    from tma2.timelate.run import history_reference
    from tma2.timelate.systems import c_parameters

    split_fast.patch()
    plan = json.loads(Path(a.plan).read_text())
    sp, work = plan["splits"][a.split], Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    lost = bool(sp["bearing_loss"])
    if "real" in sp:
        both = real_periods(sp["real"], sp["ranges"], a.start, a.n, lost)
    else:
        from tma2.timelate.periods import iter_periods

        f = pack(work, sp["ranges"], sp.get("condition"), plan["count"], plan["seed"])
        # split_dev.periods reads <work>/<split>/train.f32pack; a name ending in L loses bearings
        name = f.parent.name + ("L" if lost else "")
        ps = [p for p in sd.periods(str(work), name, a.start + a.n) if p.ordinal >= a.start]
        both = [(p, next(iter(iter_periods(str(f), p.ordinal, 1)))) for p in ps]
    ps = [p for p, _ in both]
    cut = {p.ordinal: q for p, q in both}
    nets = {k: (v, network(v, work)) for k, v in plan["networks"].items()}
    c = c_parameters(plan["gh_plan"])
    problems, joined = work / "problems.json", work / "joined.json"
    problems.write_text(json.dumps([
        {"ordinal": p.ordinal, "t_s": p.t.tolist(), "bearing_rad": p.z.tolist(),
         "own_x_m": p.own[:, 0].tolist(), "own_y_m": p.own[:, 1].tolist(),
         "sigma_rad": p.sigma, "bearing_valid": [int(x) for x in p.valid]} for p in ps]))  # fmt: skip
    subprocess.run(
        ["node", "scripts/research/split_joined.mjs", str(problems), str(joined)], check=True
    )
    J = {d["ordinal"]: d for d in json.loads(joined.read_text())}
    paged = page(ps, lost, work) if plan.get("page") else {}
    out = []
    for p in ps:
        j, took = J[p.ordinal], {}
        r: dict[str, Any] = {"ordinal": p.ordinal, "minutes": float(p.t[-1]) / 60,
                             "true": p.spans.round(1).tolist(),
                             "own_turns": p.own_turns.round(1).tolist()}  # fmt: skip
        r["joined"] = {"spans": j["spans"],
                       "err": sr.errors(sr.chord(np.array(j["theta"]), j["knots"], p.t), p)}  # fmt: skip
        t0 = time.perf_counter()
        got = control(p, cut[p.ordinal], plan["settings"], c) if plan.get("ctl", True) else None
        took["ctl"] = time.perf_counter() - t0
        r["ctl"] = None if got is None else {"spans": got[1].tolist(), "err": sr.errors(got[0], p)}
        t0 = time.perf_counter()
        cands, path = sd.search(p.pb, "control")
        took["search"] = time.perf_counter() - t0
        r["cands"] = [brief(sd.record(h), p) for h in cands]
        r["path"] = [brief(sd.record(h), p) for h in path]
        if plan.get("wide"):  # the same search from the best three starts instead of one
            t0 = time.perf_counter()
            wc, wp = sd.search(p.pb, "starts3")
            took["wide"] = time.perf_counter() - t0
            r["wide"] = [brief(sd.record(h), p) for h in wc + wp]
        px = sd.prepared(p.pb)
        r["nets"] = {}
        for k, (v, net) in nets.items():
            t0 = time.perf_counter()
            prob, track = net(sd.filled(p) if v["fill_gaps"] and lost else p)
            fits = [
                sd.record(sd.refit(px, sd.net_spans(prob, q, len(p.t)), track, sd.PRIORS["v3"]))
                for q in v["thresholds"]
            ]
            took[k] = time.perf_counter() - t0
            r["nets"][k] = {"prob": prob.round(4).tolist(), "own_track": sr.errors(track, p),
                            "fits": [brief(h, p) for h in fits]}  # fmt: skip
        ref = history_reference(p.pb, p.spans, p.kinds, sd.PRIORS["v3"])[0]
        r["told"] = {"spans": r["true"], "err": sr.errors(ref, p)}
        if p.ordinal in paged:
            r["page"] = paged[p.ordinal]
        r["took"] = took
        out.append(r)
        print(p.ordinal, {k: round(x, 1) for k, x in took.items()}, flush=True)
    Path(a.out).write_text(json.dumps({"split": a.split, "seed": plan["seed"], "periods": out}))


def best(
    hs: list[dict[str, Any]], prob: np.ndarray | None = None, w: float = 0.0, margin: float = 0.0
) -> dict:
    """The history of the highest score, or with a margin the one of fewest turns within it."""
    fin = [h for h in hs if np.isfinite(h["evq"])]
    sc = [h["evq"] + (w * sr.token_loglik(prob, h["spans"]) if w else 0.0) for h in fin]
    i = int(np.argmax(sc))
    if margin > 0:
        near = [j for j in range(len(fin)) if sc[i] - sc[j] < margin]
        i = min(near, key=lambda j: (len(fin[j]["spans"]), -sc[j]))
    return fin[i]


def systems(r: dict[str, Any], plan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if "pool" in r:  # the first development run stored the path, from its full history, last
        p = r["pool"]
        i = next(
            j
            for j in range(1, len(p))
            if (p[j]["evq"], p[j]["spans"]) == (p[0]["evq"], p[0]["spans"])
        )
        r["cands"], r["path"] = p[:i], p[i:]
    pool = r["cands"] + r["path"]
    out = {"joined": r["joined"], "ctl": r["ctl"], "search": sr.declare(r["path"], 1.0),
           "search, most evidence": best(pool)}  # fmt: skip
    for k, n in r["nets"].items():
        v, prob = plan["networks"][k], np.array(n["prob"])
        out[f"search+{k}"] = best(pool + n["fits"], prob, v["weight"])
        for q in plan["net_alone"]:
            s = sd.net_spans(prob, q, round(12 * r["minutes"]) + 1)
            out[f"{k} alone, {q:g}"] = {"spans": s.tolist(), "err": n["own_track"]}
    for name, v in plan.get("variants", {}).items():  # other settings of the same pool
        n = r["nets"][v["net"]]
        # "pool": "wide" takes the three-start search's histories, "both" the two searches'
        hs = {"wide": r.get("wide", []), "both": pool + r.get("wide", [])}.get(v.get("pool"), pool)
        out[name] = best(hs + n["fits"], np.array(n["prob"]), v["weight"], v["margin"])
    if not plan.get("ctl", True):
        del out["ctl"]
    if "page" in r:  # the browser's port, its own search on the same bearings
        out["page"] = {"spans": r["page"]["spans"], "err": [r["page"]["err"], np.nan, np.nan]}
    out["told"] = r["told"]
    return out


def turns(rows: list[dict], name: str, tol: float) -> dict[str, float]:
    f = i = T = q = 0
    for r in rows:
        inv, miss = sr.match(r[name]["spans"], r["told"]["spans"], tol)
        n = len(r["told"]["spans"])
        f, i, T, q = f + n - miss, i + inv, T + n, q + (len(r[name]["spans"]) > 0)
    return {"found": f, "invented": i, "true": T, "periods_given_a_turn": q / len(rows),
            "f1": 2 * f / (f + i + T) if T else float("nan")}  # fmt: skip


def share(x: np.ndarray) -> dict[str, float]:
    ix = np.random.default_rng(17).integers(0, x.size, (4000, x.size))
    lo, hi = np.quantile(x[ix].mean(axis=1), [0.025, 0.975])
    return {"share": float(x.mean()), "lo": float(lo), "hi": float(hi), "unit_count": int(x.size)}


def holds(rule: dict[str, Any], v: dict[str, float]) -> bool:
    """A gain or cost line is met only with the whole interval on its good side."""
    return v["hi"] < rule["below"] if "below" in rule else v["lo"] > rule["above"]


def read(a: argparse.Namespace) -> None:
    plan = json.loads(Path(a.plan).read_text())
    data: dict[str, list[dict]] = {}
    for f in sorted(Path(a.shards).rglob("*.json")):
        z = json.loads(f.read_text())
        if isinstance(z, dict) and "periods" in z and z["seed"] == plan["seed"]:
            data.setdefault(z["split"], []).extend(z["periods"])
    lines = [
        f"# Leg splitters, seed {plan['seed']} (generated by `scripts/research/split_fresh.py`)"
    ]
    res: dict[str, Any] = {"splits": {}, "estimands": {}}
    S: dict[str, list[dict]] = {}
    for split, v in plan["splits"].items():
        raw = sorted(data.get(split, []), key=lambda r: r["ordinal"])
        # real periods with more derived manoeuvres than the search may declare are left out
        want = [r["ordinal"] for r in raw] if "real" in v and raw else list(range(v["periods"]))
        if [r["ordinal"] for r in raw] != want:
            raise SystemExit(f"{split}: {len(raw)} periods, the plan has {v['periods']}")
        lines.append(f"\n## {v['title']}: {len(raw)} periods\n")
        unanswered = sum(r["ctl"] is None for r in raw)
        for r in raw:  # a control without an answer is scored as its worst case
            r["ctl"] = r["ctl"] or {"spans": [], "err": [CEILING, 180.0, 20.0]}
        S[split] = rows = [systems(r, plan) for r in raw]
        lines += [f"`ctl` gave no answer on {unanswered}.\n",
                  "| system | found | invented | F1 (60 / 120 / 240 s) | periods given a turn |"
                  " range % | course ° | speed m/s |", "|" + "---|" * 8]  # fmt: skip
        for name in rows[0]:
            t = {q: turns(rows, name, q) for q in (60.0, 120.0, 240.0)}
            e = np.median([r[name]["err"] for r in rows], axis=0)
            x = t[120.0]
            f1 = " / ".join(f"{u['f1']:.2f}" for u in t.values()) if x["true"] else "–"
            lines.append(f"| {name} | {x['found']} of {x['true']} | {x['invented']} | {f1} |"
                         f" {x['periods_given_a_turn']:.2f} | {100 * e[0]:.1f} | {e[1]:.1f} |"
                         f" {e[2]:.2f} |")  # fmt: skip
            res["splits"].setdefault(split, {})[name] = {"turns": t, "median": e.tolist()}
        sec = {k: [r["took"][k] for r in raw] for k in raw[0]["took"]}
        lines.append("\nSeconds a period, median and longest: " + "; ".join(
            f"{k} {np.median(s):.1f}, {max(s):.0f}" for k, s in sec.items()) + ".")  # fmt: skip
    if plan.get("page"):
        lines += ["\n## The page's 90% bands (share of display times holding the truth)\n",
                  "| split | periods | range | 50% range band | course | speed |", "|" + "---|" * 6]  # fmt: skip
        res["bands"] = {}
        for split in plan["splits"]:
            got = [r["page"]["res"]["search"] for r in data[split] if "page" in r]
            if not got:
                continue
            c = {k: share(np.array([g[k] for g in got])) for k in ("range", "range50", "course",
                                                                  "speed")}  # fmt: skip
            res["bands"][split] = c
            lines.append(f"| {split} | {len(got)} | " + " | ".join(
                f"{u['share']:.3f} [{u['lo']:.3f}, {u['hi']:.3f}]" for u in c.values()) + " |")  # fmt: skip
    lines += ["\n## Paired by period (above 1: the second system is better)\n",
              "| split | first ÷ second | range | median | better / 2x better / 2x worse | trimmed |"
              " course | speed |", "|" + "---|" * 8]  # fmt: skip
    for split, rows in S.items():
        for x, y in plan["pairs"]:
            e = [[np.array([r[n]["err"][k] for r in rows]) for n in (x, y)] for k in range(3)]
            z = [paired_ratio(*(np.clip(u, lo, hi) for u in v)) for v, (lo, hi) in
                 zip(e, ((FLOOR, CEILING), (0.1, 180.0), (0.01, 20.0)), strict=True)]  # fmt: skip
            res["estimands"][f"{split}: {x} / {y}"] = z[0] | {"course": z[1], "speed": z[2]}
            g = [f"{u['ratio']:.2f} [{u['lo']:.3f}, {u['hi']:.3f}]" for u in z]
            lines.append(f"| {split} | {x} ÷ {y} | {g[0]} | {z[0]['median_unit_ratio']:.2f} |"
                         f" {z[0]['share_better']:.2f} / {z[0]['share_2x_better']:.2f} /"
                         f" {z[0]['share_2x_worse']:.2f} | {z[0]['trim_both']:.2f} | {g[1]} |"
                         f" {g[2]} |")  # fmt: skip
        for name in rows[0]:
            given = np.array([len(r[name]["spans"]) > 0 for r in rows], float)
            res["estimands"][f"{split}: given a turn, {name}"] = share(given)
    for split, rows in S.items():  # paired differences of the share of periods given a turn
        for x, y in plan.get("rate_pairs", []):
            d = np.array([float(len(r[y]["spans"]) > 0) - float(len(r[x]["spans"]) > 0)
                          for r in rows])  # fmt: skip
            res["estimands"][f"{split}: given a turn, {y} minus {x}"] = share(d)
    lines += [
        "\n## The plan's rules\n",
        "| candidate | rule | reading | holds |",
        "|---|---|---|---|",
    ]

    def test(who: str, rule: dict[str, Any], **names: str) -> bool:
        key = rule["estimand"].format(**names)
        v = res["estimands"][key]
        ok = holds(rule, v)
        line = f"below {rule['below']}" if "below" in rule else f"above {rule['above']}"
        lines.append(f"| {who} | {rule['name']}: {key} wholly {line} |"
                     f" {v.get('ratio', v.get('share')):.3f} [{v['lo']:.3f}, {v['hi']:.3f}] |"
                     f" {'yes' if ok else 'no'} |")  # fmt: skip
        return ok

    # Candidates run from the simplest to the most elaborate; a later one replaces the one
    # standing only by passing its own rules and being shown better than it.
    built = None
    for cand in plan.get("candidates", []):
        passed = all([test(cand, x, candidate=cand) for x in plan["rules"]])
        if built is not None:
            better = [
                test(f"{cand} over {built}", x, candidate=cand, standing=built)
                for x in plan["replace"]
            ]
            passed = passed and all(better)
        built = cand if passed else built
    res["built"] = built
    lines.append(f"\nBuilt behind the display by the rules: **{built or 'nothing'}**.")
    dest = Path(a.out)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "tables.md").write_text("\n".join(lines) + "\n")
    (dest / "summary.json").write_text(json.dumps(res, indent=1) + "\n")
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="what", required=True)
    s, r = sub.add_parser("shard"), sub.add_parser("read")
    for x in (s, r):
        x.add_argument("--plan", required=True)
        x.add_argument("--out", required=True)
    s.add_argument("--split", required=True)
    s.add_argument("--start", type=int, required=True)
    s.add_argument("--n", type=int, required=True)
    s.add_argument("--work", required=True)
    r.add_argument("--shards", required=True)
    a = ap.parse_args()
    (shard if a.what == "shard" else read)(a)


if __name__ == "__main__":
    main()
