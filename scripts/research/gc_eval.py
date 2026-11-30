"""Spec 042: every declaration setting read from tma2-hcut's stored paths.

    uv run python scripts/research/gc_eval.py --man <dir>... --held <dir>... --out <record> \
        [--man-pack seed=<pack> ...] [--held-pack seed=<pack> ...] [--setting '<Follow JSON>']

Each directory holds one run's ``hcut-<condition>-*.json``; several runs (seeds, conditions) are
pooled by condition. For every setting of configs/gc/protocol.json's grid: the held-course
false-manoeuvre rate by condition and the gated control ÷ the cut control on manoeuvring
engagements (geometric mean over engagements of the per-engagement median error over the scored
rows). The protocol's selection rule picks a setting; ``--setting`` reads a given one instead.
For the chosen setting, with engagement-bootstrap intervals: the rates and their paired
differences from the hardened control, the ratios in range, course and speed against the cut
control and the hardened one, the error ratio on held-course engagements, how often each flag
fires, and each part alone. Every system is read from the same stored search.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import hc_eval as hc
import numpy as np

from tma2.headroom.follow import Follow, declare, flagged

ROOT = Path(__file__).resolve().parents[2]
BOOT = 2000
NAMES = {"off": "clean", "out-central": "outliers", "corr-central": "correlated",
         "bias-central": "slow bias", "sigma-central": "untold sd", "all-central": "primary",
         "cbs-central": "primary without outliers"}  # fmt: skip


def grid(proto: dict[str, Any]) -> list[Follow]:
    w = proto["walk"]
    out = []
    for nm in proto["none_margins"]:
        base = {"margin": w["margin"], "quiet": w["quiet"], "none_margin": nm}
        out.append(Follow(**base))
        if "families" not in proto:  # the first step
            out += [Follow(**base, t_lo=t) for t in proto["one_level"]]
            out += [Follow(**base, t_lo=lo, t_hi=hi, **fl)
                    for lo in proto["t_lo"] for hi in proto["t_hi"] for fl in proto["flags"]]  # fmt: skip
            continue
        fam = proto["families"]
        for lo in proto["t_lo"]:
            for hi in proto["t_hi"]:
                lv = {"t_lo": lo, "t_hi": hi}
                out += [Follow(**base, **lv, share=0.2, scale=v) for v in fam["A"]["scale"]]
                out.append(Follow(**base, **lv, share=0.2, norm=True))
                out += [Follow(**base, **lv, rise=r, norm=True) for r in fam["C"]["rise"]]
    return out


FIRST = Follow(t_lo=15, t_hi=115, share=0.2)  # the first step's selected setting
ONE_LEVEL = (15, 25, 60, 90, 115)


def label(s: Follow) -> str:
    parts = []
    if (s.margin, s.quiet) != (1.0, 0.01):
        parts.append(f"margin {s.margin:g}, quiet {s.quiet:g}")
    if s.none_margin is not None:
        parts.append(f"last look {s.none_margin:g}")
    if s.t_lo is not None:
        if s.t_hi is None:
            parts.append(f"gate {s.t_lo:g}")
        else:
            fl = " or ".join(
                x for x in (f"edits ≥ {s.edits}" if s.edits is not None else "",
                            f"share ≥ {s.share:g}" if s.share is not None else "",
                            f"scale ≥ {s.scale:g}" if s.scale is not None else "",
                            f"rise ≥ {s.rise:g}" if s.rise is not None else "") if x
            )  # fmt: skip
            parts.append(f"gate {s.t_lo:g} / {s.t_hi:g} where {fl}")
        if s.norm:
            parts[-1] += ", scan ÷ scale"
    return "; ".join(parts) or "cut control"


def read(e: dict[str, Any], s: Follow) -> tuple[np.ndarray, np.ndarray] | None:
    """([rows, 3] absolute errors: log range, course rad, speed m/s; [rows] declared counts)."""
    err, cnt = [], []
    for j, (row, tr) in enumerate(zip(e["variants"]["full"], e["truth"], strict=True)):
        if row["path"] is None:
            return None
        h = row["path"][declare(row, s)]
        x, y, vx, vy = h["state"]
        ox, oy = e["own"][j]
        course = math.atan2(vx, vy)
        dc = abs(math.atan2(math.sin(course - tr[1]), math.cos(course - tr[1])))
        err.append([abs(math.log(math.hypot(x - ox, y - oy) / tr[0])), dc,
                    abs(math.hypot(vx, vy) - tr[2])])  # fmt: skip
        cnt.append(len(h["spans"]))
    return np.asarray(err), np.asarray(cnt)


class Data:
    def __init__(self, man: dict[str, list[Any]], held: dict[str, list[Any]]) -> None:
        self.man, self.held = man, held
        self.cache: dict[tuple[str, str, Follow], list[Any]] = {}

    def get(self, kind: str, c: str, s: Follow) -> list[Any]:
        key = (kind, c, s)
        if key not in self.cache:
            self.cache[key] = [read(e, s) for e in getattr(self, kind)[c]]
        return self.cache[key]

    def false_rate(self, c: str, s: Follow) -> float:
        got = [r for r in self.get("held", c, s) if r is not None]
        return float(np.mean([r[1].max() > 0 for r in got]))

    def cost(self, c: str, s: Follow, base: Follow, kind: str = "man",
             rng: np.random.Generator | None = None) -> list[dict[str, Any]]:  # fmt: skip
        pairs = [(a, b) for a, b in zip(self.get(kind, c, s), self.get(kind, c, base), strict=True)
                 if a is not None and b is not None]  # fmt: skip
        return hc.ratio([a[0] for a, _ in pairs], [b[0] for _, b in pairs], rng)


def load(dirs: list[str], packs: list[str] | None) -> dict[str, list[Any]]:
    by_seed = dict(p.split("=", 1) for p in packs or [])
    out: dict[str, list[Any]] = {}
    for d in dirs:
        seed = json.loads((Path(d) / "run.json").read_text()).get("seed")
        side = Path(d) / "scale.json"
        scale = json.loads(side.read_text()) if side.exists() else {}
        for c, es in hc.load(d, by_seed.get(str(seed))).items():
            for e in es if c in scale else []:
                e["sigma_ratio"] = scale[c]["_sigma_ratio"][str(e["ordinal"])]
                for row in e["variants"]["full"]:
                    row["scale"], row["rise"] = scale[c][str(e["ordinal"])][str(row["k"])]
            out.setdefault(c, []).extend(es)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--man", nargs="+", required=True)
    ap.add_argument("--held", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--man-pack", nargs="*")
    ap.add_argument("--held-pack", nargs="*")
    ap.add_argument("--setting", help="a Follow block as JSON; read instead of selecting")
    ap.add_argument("--protocol", default="configs/gc/protocol.json")
    a = ap.parse_args()
    proto = json.loads((ROOT / a.protocol).read_text())
    man = load(a.man, a.man_pack)
    held = {c: [e for e in es if not e["manoeuvres"]]
            for c, es in load(a.held, a.held_pack).items()}  # fmt: skip
    d = Data(man, held)
    ctl = Follow(**proto["controls"]["cut-ctl"])
    hard = Follow(**proto["controls"]["cut-hard"])
    prim = proto["primary"]
    order = [c for c in proto["conditions"] if c in man or c in held]
    mc, hcs = [c for c in order if c in man], [c for c in order if c in held]
    mixes = [c for c in (prim, "cbs-central") if c in held]

    table = []
    for s in grid(proto):
        table.append({"setting": s, "label": label(s),
                      "held": {c: d.false_rate(c, s) for c in hcs},
                      "man": {c: d.cost(c, s, ctl)[0]["ratio"] for c in mc}})  # fmt: skip
    line = float(proto["selection"]["cost_line"])
    ok = [t for t in table if max(t["man"].values()) <= line]

    def key(t: dict[str, Any]) -> tuple[Any, ...]:
        s: Follow = t["setting"]
        return (max(t["held"][c] for c in mixes), max(t["man"].values()),
                s.none_margin is not None, s.t_lo or 0.0, s.t_hi or 0.0)  # fmt: skip

    hard_prim = d.false_rate(prim, hard)
    chosen = min(ok, key=key)["setting"] if ok else ctl
    stop = (not ok) or key(min(ok, key=key))[0] >= 0.5 * hard_prim
    if a.setting:
        chosen = Follow.of(json.loads(a.setting))
    rng = np.random.default_rng(42)

    def rate_ci(flags: np.ndarray) -> dict[str, Any]:
        bt = flags[rng.integers(0, flags.size, (BOOT, flags.size))].mean(1)
        return {"n": int(flags.size), "rate": float(flags.mean()),
                "ci": [float(np.quantile(bt, 0.025)), float(np.quantile(bt, 0.975))]}  # fmt: skip

    def any_false(c: str, s: Follow) -> np.ndarray:
        return np.array([float(r[1].max() > 0) for r in d.get("held", c, s) if r is not None])

    systems = {"cut-ctl": ctl, "cut-hard": hard, "cut-gate": chosen}
    full: dict[str, Any] = {"held": {}, "man": {}, "held_error": {}, "flags": {}}
    for c in hcs:
        fl = {n: any_false(c, s) for n, s in systems.items()}
        mom = {n: float(np.mean(np.concatenate([r[1] > 0 for r in d.get("held", c, s)
                                                if r is not None])))
               for n, s in systems.items()}  # fmt: skip
        full["held"][c] = {n: rate_ci(v) for n, v in fl.items()}
        full["held"][c]["moments"] = mom
        for other in ("cut-hard", "cut-ctl"):
            diff = fl["cut-gate"] - fl[other]
            bt = diff[rng.integers(0, diff.size, (BOOT, diff.size))].mean(1)
            full["held"][c][f"gate_minus_{other}"] = {
                "diff": float(diff.mean()),
                "ci": [float(np.quantile(bt, 0.025)), float(np.quantile(bt, 0.975))]}  # fmt: skip
        full["held_error"][c] = {"gate_over_ctl": d.cost(c, chosen, ctl, "held", rng),
                                 "hard_over_ctl": d.cost(c, hard, ctl, "held", rng)}  # fmt: skip
    for c in mc:
        full["man"][c] = {"gate_over_ctl": d.cost(c, chosen, ctl, "man", rng),
                          "gate_over_hard": d.cost(c, chosen, hard, "man", rng),
                          "hard_over_ctl": d.cost(c, hard, ctl, "man", rng)}  # fmt: skip
    for kind, cs in (("held", hcs), ("man", mc)):
        for c in cs:
            rows = [r for e in getattr(d, kind)[c] for r in e["variants"]["full"]
                    if r["path"] is not None]  # fmt: skip
            scan = [r["scan"].get("whole") for r in rows]
            full["flags"].setdefault(kind, {})[c] = {
                "rows": len(rows),
                "flagged": float(np.mean([flagged(r, chosen) for r in rows])),
                "edits_1": float(np.mean([r["edited"] >= 1 for r in rows])),
                "edits_2": float(np.mean([r["edited"] >= 2 for r in rows])),
                "share_0.2": float(np.mean([r["share"] >= 0.2 for r in rows])),
                "share_0.4": float(np.mean([r["share"] >= 0.4 for r in rows])),
                **(
                    {}
                    if "scale" not in rows[0]
                    else {
                        "scale_p50": float(np.median([r["scale"] for r in rows])),
                        "scale_1.2": float(np.mean([r["scale"] >= 1.2 for r in rows])),
                        "scale_1.4": float(np.mean([r["scale"] >= 1.4 for r in rows])),
                        "scale_1.7": float(np.mean([r["scale"] >= 1.7 for r in rows])),
                        "rise_1.3": float(np.mean([r["rise"] >= 1.3 for r in rows])),
                        "rise_1.6": float(np.mean([r["rise"] >= 1.6 for r in rows])),
                    }
                ),
                "scan_p50": float(np.median([x for x in scan if x is not None])),
                "scan_p95": float(np.percentile([x for x in scan if x is not None], 95)),
                "not_scanned": float(np.mean([x is None for x in scan])),
                "path_without_quiet_end": float(
                    np.mean([bool(r["path"][-1]["spans"]) for r in rows])
                ),
            }
    w = {"margin": chosen.margin, "quiet": chosen.quiet}
    second = "families" in proto
    lo = chosen.t_lo if chosen.t_lo is not None else 15.0
    hi = chosen.t_hi if chosen.t_hi is not None else 115.0
    ed = chosen.edits if chosen.edits is not None else 1
    sh = chosen.share if chosen.share is not None else 0.2
    nmg = chosen.none_margin if chosen.none_margin is not None else 5.0
    two = {"t_lo": lo, "t_hi": hi}
    parts = {
        f"last look {nmg:g} only": Follow(**w, none_margin=nmg),
        f"gate {lo:g} everywhere": Follow(**w, t_lo=lo),
        f"gate {hi:g} everywhere": Follow(**w, t_lo=hi),
        f"gate {lo:g} / {hi:g} where edits ≥ {ed}": Follow(**w, **two, edits=ed),
        f"gate {lo:g} / {hi:g} where share ≥ {sh:g}": Follow(**w, **two, share=sh),
    }
    if second:
        sc = chosen.scale if chosen.scale is not None else 1.4
        parts |= {
            f"gate {lo:g} / {hi:g} where scale ≥ {sc:g}": Follow(**w, **two, scale=sc),
            f"gate {lo:g} / {hi:g} where share ≥ {sh:g} or scale ≥ {sc:g}": Follow(
                **w, **two, share=sh, scale=sc),
            f"gate {lo:g} / {hi:g} where share ≥ {sh:g}, scan ÷ scale": Follow(
                **w, **two, share=sh, norm=True),
            "the first step's selected gate": FIRST,
        }  # fmt: skip
    else:
        parts[f"gate {lo:g} / {hi:g} where either"] = Follow(**w, **two, edits=ed, share=sh)
    parts["the setting read"] = chosen
    alone = {
        n: {"held": {c: d.false_rate(c, s) for c in hcs},
            "man": {c: d.cost(c, s, ctl)[0]["ratio"] for c in mc}}
        for n, s in parts.items()
    }  # fmt: skip
    # a gate told the condition: for each condition its own one-level threshold
    told = {
        str(t): {"held": {c: d.false_rate(c, Follow(**w, t_lo=t)) for c in hcs},
                 "man": {c: d.cost(c, Follow(**w, t_lo=t), ctl)[0]["ratio"] for c in mc}}
        for t in proto.get("one_level", ONE_LEVEL)
    }  # fmt: skip
    by_sd: dict[str, Any] = {}
    bands = ((0.0, 0.9), (0.9, 1.1), (1.1, 1.3), (1.3, 9.0))
    for c in hcs:
        es = held[c]
        if not all("sigma_ratio" in e for e in es) or max(e["sigma_ratio"] for e in es) < 1.05:
            continue
        for a0, b0 in bands:
            ix = [i for i, e in enumerate(es) if a0 <= e["sigma_ratio"] < b0]
            if not ix:
                continue
            scan = [r["scan"]["whole"] for i in ix for r in es[i]["variants"]["full"]
                    if r["path"] is not None and r["scan"].get("whole") is not None]  # fmt: skip
            row = {"n": len(ix), "scan_p95": float(np.percentile(scan, 95))}
            for n, sy in systems.items():
                got = [d.get("held", c, sy)[i] for i in ix]
                row[n] = float(np.mean([g[1].max() > 0 for g in got if g is not None]))
            by_sd.setdefault(c, {})[f"{a0:g} to {b0:g}"] = row

    def js(s: Follow) -> dict[str, Any]:
        return {k: v for k, v in s.__dict__.items() if v is not None}

    summary = {
        "protocol": proto, "runs": {"man": a.man, "held": a.held},
        "counts": {"man": {c: len(man[c]) for c in mc}, "held": {c: len(held[c]) for c in hcs}},
        "grid": [{"setting": js(t["setting"]), "label": t["label"], "held": t["held"],
                  "man": t["man"]} for t in table],
        "within_line": len(ok), "selected": js(min(ok, key=key)["setting"]) if ok else None,
        "stop_rule_fires": bool(stop), "chosen": js(chosen), "chosen_label": label(chosen),
        "hard_false_primary": hard_prim, "systems": full, "alone": alone, "one_level": told, "by_true_sd": by_sd,
    }  # fmt: skip

    def nm(c: str) -> str:
        return NAMES.get(c, c)

    L = ["# Spec 042: declarations read from stored searches", "",
         f"Manoeuvring engagements: {summary['counts']['man']}; held course: "
         f"{summary['counts']['held']}. {len(ok)} of {len(table)} settings within the selection "
         f"cost line ({line}). Setting read: **{label(chosen)}**"
         + (" (given)." if a.setting else " (selected).")
         + (" The stop rule fires." if stop and not a.setting else ""), ""]  # fmt: skip
    L += ["## Held course: share of engagements with a false manoeuvre", "",
          "| condition | cut-ctl | cut-hard | cut-gate | gate − hard (paired) | moments: ctl / hard / gate |",
          "|---|---|---|---|---|---|"]  # fmt: skip
    for c in hcs:
        h = full["held"][c]

        def f(n: str, h: dict[str, Any] = h) -> str:
            return f"{h[n]['rate']:.3f} [{h[n]['ci'][0]:.3f}, {h[n]['ci'][1]:.3f}]"

        g = h["gate_minus_cut-hard"]
        m = h["moments"]
        L.append(f"| {nm(c)} | {f('cut-ctl')} | {f('cut-hard')} | {f('cut-gate')} | "
                 f"{g['diff']:+.3f} [{g['ci'][0]:+.3f}, {g['ci'][1]:+.3f}] | "
                 f"{m['cut-ctl']:.3f} / {m['cut-hard']:.3f} / {m['cut-gate']:.3f} |")  # fmt: skip

    def cell(q: dict[str, Any]) -> str:
        return f"{q['ratio']:.3f} [{q['ci'][0]:.3f}, {q['ci'][1]:.3f}]"

    L += ["", "## Manoeuvring: error ratios per engagement (range; course; speed)", "",
          "| condition | gate ÷ ctl | hard ÷ ctl | gate ÷ hard | gate ÷ ctl, range: median, twice as bad, twice as good |",
          "|---|---|---|---|---|"]  # fmt: skip
    for c in mc:
        m = full["man"][c]
        q = m["gate_over_ctl"][0]
        L.append(f"| {nm(c)} | " + " | ".join("; ".join(cell(x) for x in m[k])
                                              for k in ("gate_over_ctl", "hard_over_ctl",
                                                        "gate_over_hard"))
                 + f" | {q['median']:.2f}, {q['twice_as_bad']:.3f}, {q['twice_as_good']:.3f} |")  # fmt: skip
    L += [
        "",
        "## Held course: error ratios per engagement (range; course; speed)",
        "",
        "| condition | gate ÷ ctl | hard ÷ ctl |",
        "|---|---|---|",
    ]
    for c in hcs:
        m = full["held_error"][c]
        L.append(f"| {nm(c)} | " + " | ".join("; ".join(cell(x) for x in m[k])
                                              for k in ("gate_over_ctl", "hard_over_ctl")) + " |")  # fmt: skip
    L += ["", "## What the row's own estimates read (share of scored moments; the scan statistic)",
          "",
          "| targets | condition | edits ≥ 1 | share ≥ 0.2 | share ≥ 0.4 | scale, median | scale ≥ 1.2 | scale ≥ 1.4 | scale ≥ 1.7 | rise ≥ 1.3 | rise ≥ 1.6 | flagged by the setting read | scan, median | scan, 95th percentile |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for kind, by in full["flags"].items():
        for c, v in by.items():
            sc = (" | ".join(f"{v[k]:.2f}" for k in ("scale_p50", "scale_1.2", "scale_1.4",
                                                     "scale_1.7", "rise_1.3", "rise_1.6"))
                  if "scale_p50" in v else " | ".join(["n/a"] * 6))  # fmt: skip
            L.append(f"| {'quiet' if kind == 'held' else 'manoeuvring'} | {nm(c)} | "
                     f"{v['edits_1']:.3f} | {v['share_0.2']:.3f} | {v['share_0.4']:.3f} | {sc} | "
                     f"{v['flagged']:.3f} | {v['scan_p50']:.0f} | {v['scan_p95']:.0f} |")  # fmt: skip
    if by_sd:
        L += ["", "## Held course by the true bearing sd over the stated one (the truth; a "
              "reading, not an input)", "",
              "| condition | true ÷ stated sd | engagements | scan, 95th percentile | false: cut-ctl | cut-hard | cut-gate |",
              "|---|---|---|---|---|---|---|"]  # fmt: skip
        for c, by in by_sd.items():
            for band, v in by.items():
                L.append(
                    f"| {nm(c)} | {band} | {v['n']} | {v['scan_p95']:.0f} | "
                    f"{v['cut-ctl']:.3f} | {v['cut-hard']:.3f} | {v['cut-gate']:.3f} |"
                )
    head = ("| | " + " | ".join(f"false, {nm(c)}" for c in hcs) + " | "
            + " | ".join(f"cost, {nm(c)}" for c in mc) + " |")  # fmt: skip
    sep = "|---|" + "---|" * (len(hcs) + len(mc))

    def trow(name: str, hd: dict[str, float], mn: dict[str, float]) -> str:
        return (f"| {name} | " + " | ".join(f"{hd[c]:.3f}" for c in hcs) + " | "
                + " | ".join(f"{mn[c]:.3f}" for c in mc) + " |")  # fmt: skip

    L += ["", "## Each part alone (false rate on held course; range cost ÷ cut-ctl)", "", head, sep]
    L += [trow(n, v["held"], v["man"]) for n, v in alone.items()]
    L += [
        "",
        "## One threshold everywhere, by condition: what a gate told the condition could choose",
        "",
        head,
        sep,
    ]
    L += [trow(f"gate {t}", v["held"], v["man"]) for t, v in told.items()]
    L += [trow("cut-hard", {c: full["held"][c]["cut-hard"]["rate"] for c in hcs},
               {c: full["man"][c]["hard_over_ctl"][0]["ratio"] for c in mc})]  # fmt: skip
    L += ["", "## Settings within the selection line, best first", "", head, sep]
    L += [trow(t["label"], t["held"], t["man"]) for t in sorted(ok, key=key)[:20]]
    L += ["", "## The grid's frontier without the line (lowest worse-mix false rate per cost band)",
          "", head, sep]  # fmt: skip
    for lo, hi in ((0, 1.01), (1.01, 1.02), (1.02, 1.03), (1.03, 1.05), (1.05, 1.10), (1.10, 9)):
        band = [t for t in table if lo < max(t["man"].values()) <= hi]
        if band:
            t = min(band, key=key)
            L.append(trow(f"worst cost in ({lo}, {hi}]: {t['label']}", t["held"], t["man"]))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (out / "tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
