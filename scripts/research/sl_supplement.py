"""Spec 040 supplement, written after the review panel (post hoc; nothing here is registered).

    uv run python scripts/research/sl_supplement.py <e1 record> <dir with <cond>/errors.npz> <out>

1. U (the share of C″'s misses under the threshold) by how long the change had been over at the
   row it is read at: the registered reading mixes "not yet" with "undetectable".
2. C″-robust ÷ T0 and cut control ÷ T0 per engagement (median absolute log range error over the
   scored rows), by what C″ did with the engagement's true changes: missed a detectable one,
   missed only undetectable ones, missed none. And each class's share of the summed log gap.
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

BOOT = 2000
DT = 10.0


def _gm(lr: np.ndarray, rng: np.random.Generator) -> dict[str, Any]:
    if lr.size == 0:
        return {"n": 0}
    b = lr[rng.integers(0, lr.size, (BOOT, lr.size))].mean(1)
    return {"n": int(lr.size), "ratio": float(np.exp(lr.mean())),
            "ci": [float(np.exp(np.quantile(b, 0.025))), float(np.exp(np.quantile(b, 0.975)))],
            "median": float(np.exp(np.median(lr))), "twice_as_bad": float((lr > np.log(2)).mean())}  # fmt: skip


def main() -> int:
    e1, runs, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    rng = np.random.default_rng(40)
    res: dict[str, Any] = {}
    lines = ["# Supplement (post hoc, after the panel; not registered)", ""]
    for cond in ("off", "all-central"):
        with gzip.open(e1 / f"rows-{cond}.json.gz", "rt") as f:
            rows = json.load(f)
        miss = [r for r in rows if r["c2@120"] is False]
        rec: dict[str, Any] = {"recency": {}, "classes": {}}
        lines += [f"## {cond}", "", "| time since the change ended, at the row read | C″'s misses | U (under threshold) |",
                  "|---|---|---|"]  # fmt: skip
        for label, lo, hi in (("still in progress", -1e9, 0), ("under 5 min", 0, 30),
                              ("5 to 15 min", 30, 90), ("over 15 min", 90, 1e9),
                              ("at least 5 min", 30, 1e9)):  # fmt: skip
            sub = [r for r in miss if lo <= r["rows_since_end"] < hi]
            u = float(np.mean([not r["det"] for r in sub])) if sub else float("nan")
            rec["recency"][label] = {"n": len(sub), "U": u}
            lines.append(f"| {label} | {len(sub)} | {u:.3f} |")
        e = np.load(runs / cond / "errors.npz")
        ords = e["ordinal"]

        def per(name: str, e: Any = e, ords: np.ndarray = ords) -> dict[int, float]:
            a = np.abs(e[f"err_{name}"][:, 0])
            return {int(o): float(np.median(a[ords == o])) for o in np.unique(ords)
                    if np.isfinite(a[ords == o]).all()}  # fmt: skip

        t0, c2, cut = per("T0"), per("c2-robust"), per("cut-ctl")
        cls: dict[int, str] = {}
        for o in t0:
            mine = [r for r in rows if r["ordinal"] == o]
            if any(r["c2@120"] is False and r["det"] for r in mine):
                cls[o] = "missed a detectable change"
            elif any(r["c2@120"] is False for r in mine):
                cls[o] = "missed only undetectable changes"
            elif mine:
                cls[o] = "found every change begun"
            else:
                cls[o] = "no change begun by a scored row"
        common = [o for o in t0 if o in c2 and o in cut and min(t0[o], c2[o], cut[o]) > 0]
        total = sum(np.log(c2[o] / t0[o]) for o in common)
        lines += ["", "| what C″ did | engagements | C″-robust ÷ T0 | median | twice as bad | "
                  "share of the summed log gap | cut control ÷ T0 |", "|---|---|---|---|---|---|---|"]  # fmt: skip
        for name in ("missed a detectable change", "missed only undetectable changes",
                     "found every change begun", "no change begun by a scored row"):  # fmt: skip
            os_ = [o for o in common if cls[o] == name]
            a = _gm(np.array([np.log(c2[o] / t0[o]) for o in os_]), rng)
            b = _gm(np.array([np.log(cut[o] / t0[o]) for o in os_]), rng)
            share = float(sum(np.log(c2[o] / t0[o]) for o in os_) / total) if os_ else 0.0
            rec["classes"][name] = {"c2_robust": a, "cut_ctl": b, "gap_share": share}
            if os_:
                lines.append(
                    f"| {name} | {a['n']} | {a['ratio']:.2f} [{a['ci'][0]:.2f}, {a['ci'][1]:.2f}] | "
                    f"{a['median']:.2f} | {a['twice_as_bad']:.2f} | {share:.2f} | "
                    f"{b['ratio']:.2f} [{b['ci'][0]:.2f}, {b['ci'][1]:.2f}] |"
                )
        allr = _gm(np.array([np.log(c2[o] / t0[o]) for o in common]), rng)
        lines += [f"| all | {allr['n']} | {allr['ratio']:.2f} | {allr['median']:.2f} | "
                  f"{allr['twice_as_bad']:.2f} | 1.00 | |", ""]  # fmt: skip
        res[cond] = rec
    out.mkdir(parents=True, exist_ok=True)
    (out / "supplement.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "supplement.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
