"""Spec 040 E1: are the true changes a system misses detectable?

    uv run python scripts/research/sl_e1.py --omit <dir of omit-*.json> \
        --runs <dir with <condition>/{segmentations,predictions}> --out <record> \
        [--thresholds '{"off": 25, "all-central": 60}']

Joins each true change's omission cost (tma2-omit; an oracle) with whether each system had
declared it by a scored row: C″ and C with edited bearings from their dumped segmentations, the
cut control from the manoeuvre spans in its prediction rows. A change is found at row k if a
declared transition overlaps [start − tol, end + tol] (tol 120 s; 60 and 240 beside). Each
change is read once, at the last scored row by which it had begun: the most data a causal
system scored there is given. Shares carry an engagement-bootstrap interval.
"""

from __future__ import annotations

import argparse
import glob
import gzip
import json
from pathlib import Path
from typing import Any

import numpy as np

DT = 10.0
TOLS = (60.0, 120.0, 240.0)
BOOT = 2000
SEGMENTERS = ("c2", "c2-edit")
BANDS = ((0.0, 10.0), (10.0, 25.0), (25.0, 100.0), (100.0, np.inf))


def _segments(path: Path) -> dict[tuple[int, int], list[tuple[int, int]]]:
    out: dict[tuple[int, int], list[tuple[int, int]]] = {}
    with gzip.open(path, "rt") as f:
        for ln in f:
            r = json.loads(ln)
            out[(r["ordinal"], r["prefix_row"])] = [
                (i["start_index"], i["end_index"])
                for i in r["intervals"]
                if i["kind"] == "transition"
            ]
    return out


def _declared(pred_dir: Path, name: str) -> dict[tuple[int, int], list[tuple[int, int]]]:
    out: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for path in sorted(glob.glob(str(pred_dir / "*.ndjson.gz"))):
        with gzip.open(path, "rt") as f:
            head = json.loads(f.readline())
            if head.get("estimator") != name:
                continue
            for ln in f:
                r = json.loads(ln)
                for row in r["rows"]:
                    if "declared_spans" in row:
                        k = int(round(row["timestamp_s"] / DT))
                        out[(r["ordinal"], k)] = [(a, b) for a, b in row["declared_spans"]]
    return out


def _found(m: dict[str, Any], spans: list[tuple[int, int]], tol_s: float) -> bool:
    lo, hi = m["start_index"] - tol_s / DT, m["end_index"] + tol_s / DT
    return any(a <= hi and b >= lo for a, b in spans)


def _share(rows: list[dict[str, Any]], pick, rng: np.random.Generator) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    """Share of the picked rows that are detectable, bootstrapped over engagements."""
    eng = sorted({r["ordinal"] for r in rows})
    num = np.array(
        [sum(1 for r in rows if r["ordinal"] == e and pick(r) and r["det"]) for e in eng]
    )
    den = np.array([sum(1 for r in rows if r["ordinal"] == e and pick(r)) for e in eng])
    if den.sum() == 0:
        return {"n": 0}
    idx = rng.integers(0, len(eng), (BOOT, len(eng)))
    d = den[idx].sum(1)
    v = num[idx].sum(1)[d > 0] / d[d > 0]
    return {
        "n": int(den.sum()),
        "share": float(num.sum() / den.sum()),
        "ci": [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--omit", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--thresholds", default="{}")
    ap.add_argument("--unit", default="plain", choices=("plain", "white", "plain_nf"))
    a = ap.parse_args()
    thr = json.loads(a.thresholds)
    rng = np.random.default_rng(40)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"unit": a.unit, "conditions": {}}
    lines = ["# E1: are the missed changes detectable?", ""]
    conds = sorted({json.loads(Path(p).read_text())["header"]["condition"]
                    for p in glob.glob(f"{a.omit}/omit-*-00000.json")})  # fmt: skip
    for cond in conds:
        t = float(thr.get(cond, 25.0))
        run = Path(a.runs) / cond
        systems: dict[str, dict[tuple[int, int], list[tuple[int, int]]]] = {}
        for s in SEGMENTERS:
            p = run / "segmentations" / f"{s}.ndjson.gz"
            if p.exists():
                systems[s] = _segments(p)
        cut = _declared(run / "predictions", "cut-ctl")
        if cut:
            systems["cut-ctl"] = cut
        rows: list[dict[str, Any]] = []
        negative = total = 0
        for path in sorted(glob.glob(f"{a.omit}/omit-{cond}-*.json")):
            for e in json.loads(Path(path).read_text())["engagements"]:
                ms, scored = e["manoeuvres"], e["cutoffs"]["scored"]
                for j, m in enumerate(ms):
                    ks = [k for k in scored if e["costs"][str(k)][a.unit][j] is not None]
                    if not ks:
                        continue
                    k = ks[-1]
                    c = float(e["costs"][str(k)][a.unit][j])
                    total += 1
                    negative += c < 0
                    nxt = ms[j + 1]["start_index"] if j + 1 < len(ms) else e["samples"]
                    row: dict[str, Any] = {
                        "ordinal": e["ordinal"], "change": j, "row": k, "cost": max(c, 0.0),
                        "det": max(c, 0.0) >= t, "kind": m.get("kind", "?"),
                        "range_km": e["range_at_start_m"][j] / 1000.0,
                        "rows_since_end": k - m["end_index"],
                        "zig_in_leg": bool(m["end_index"] <= e["zig_index"] < nxt),
                        "whole": e["costs"][str(e["samples"] - 1)][a.unit][j],
                    }  # fmt: skip
                    for s, tab in systems.items():
                        spans = tab.get((e["ordinal"], k))
                        for tol in TOLS:
                            row[f"{s}@{int(tol)}"] = (
                                None if spans is None else _found(m, spans, tol)
                            )
                    rows.append(row)
        out: dict[str, Any] = {
            "threshold": t, "changes": total, "negative_costs": int(negative),
            "detectable_share": float(np.mean([r["det"] for r in rows])) if rows else None,
            "median_cost": float(np.median([r["cost"] for r in rows])) if rows else None,
            "systems": {},
        }  # fmt: skip
        lines += [f"## {cond}", "",
                  f"Threshold {t:g} ({a.unit} units); {total} changes begun by a scored row, "
                  f"{out['detectable_share']:.3f} detectable there; {negative} negative costs "
                  "floored at zero.", "",
                  "| system | tol s | changes | missed | of misses, detectable | of detectable, missed | of undetectable, missed |",
                  "|---|---|---|---|---|---|---|"]  # fmt: skip
        for s in systems:
            out["systems"][s] = {}
            for tol in TOLS:
                key = f"{s}@{int(tol)}"
                have = [r for r in rows if r[key] is not None]
                miss_rate = float(np.mean([not r[key] for r in have])) if have else None
                res = {
                    "n": len(have),
                    "miss_rate": miss_rate,
                    "misses_detectable": _share(have, lambda r, key=key: not r[key], rng),
                    "detectable_missed": _rate(have, key, True, rng),
                    "undetectable_missed": _rate(have, key, False, rng),
                }
                if tol == 120.0:
                    # the same misses, by the cost on the whole window (detectable later)
                    whole = [{**r, "det": (r["whole"] or 0.0) >= t} for r in have]
                    res["misses_detectable_whole_window"] = _share(
                        whole, lambda r, key=key: not r[key], rng
                    )
                    res["by_kind"] = {
                        kind: _share([r for r in have if r["kind"] == kind],
                                     lambda r, key=key: not r[key], rng)
                        for kind in sorted({r["kind"] for r in have})
                    }  # fmt: skip
                    res["by_zig_in_leg"] = {
                        str(z): _share([r for r in have if r["zig_in_leg"] == z],
                                       lambda r, key=key: not r[key], rng)
                        for z in (True, False)
                    }  # fmt: skip
                    res["by_range_km"] = {
                        f"{lo:g}-{hi:g}": _share([r for r in have if lo <= r["range_km"] < hi],
                                                 lambda r, key=key: not r[key], rng)
                        for lo, hi in ((0, 8), (8, 16), (16, 1e9))
                    }  # fmt: skip
                    res["miss_rate_by_cost"] = {
                        f"{lo:g}-{hi:g}": {
                            "n": sum(1 for r in have if lo <= r["cost"] < hi),
                            "missed": float(np.mean([not r[key] for r in have
                                                     if lo <= r["cost"] < hi] or [np.nan])),
                        }
                        for lo, hi in BANDS
                    }  # fmt: skip
                out["systems"][s][str(int(tol))] = res
                md, dm, um = (
                    res["misses_detectable"],
                    res["detectable_missed"],
                    res["undetectable_missed"],
                )
                lines.append(
                    f"| {s} | {int(tol)} | {len(have)} | {miss_rate:.3f} | {_fmt(md)} | "
                    f"{_fmt(dm)} | {_fmt(um)} |"
                )
        lines.append("")
        summary["conditions"][cond] = out
        with gzip.open(Path(a.out) / f"rows-{cond}.json.gz", "wt") as g:
            json.dump(rows, g)
    (Path(a.out) / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (Path(a.out) / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


def _rate(
    rows: list[dict[str, Any]], key: str, det: bool, rng: np.random.Generator
) -> dict[str, Any]:
    """Share missed among the detectable (or the undetectable) changes."""
    sub = [{**r, "det": not r[key]} for r in rows if r["det"] == det]
    return _share(sub, lambda r: True, rng)


def _fmt(s: dict[str, Any]) -> str:
    if not s.get("n"):
        return "none"
    return f"{s['share']:.3f} [{s['ci'][0]:.3f}, {s['ci'][1]:.3f}] (n {s['n']})"


if __name__ == "__main__":
    raise SystemExit(main())
