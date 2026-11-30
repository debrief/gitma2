"""Spec 043 slides: two SVG charts from the synthesis summary only.

    uv run python scripts/research/rt_charts.py --out-dir site/static/img/2026-11-30-realtime-synthesis

* ``vs-t0.svg``: range error on manoeuvring targets, each system ÷ the solve told the true
  manoeuvre times, by seed (373, 374, 375), clean and under the primary bearing errors.
* ``quiet.svg``: share of quiet targets given a false manoeuvre, by system and condition, with
  the registered figures on seed 375 and spec 042's development figures in separate panels.

Input: ``experiments/20261130-rt-synthesis/summary.json``. Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT = Path("experiments/20261130-rt-synthesis/summary.json")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    from tma2.data.provenance import read_git_provenance
    from tma2.report.plots import ESTIMATORS, STYLE

    g = read_git_provenance()  # before writing anything
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    s = json.loads((ROOT / INPUT).read_text())
    green, orange, purple, grey = ESTIMATORS[0], ESTIMATORS[1], ESTIMATORS[2], ESTIMATORS[3]

    def side(name: str, note: str) -> None:
        doc = {"figure": f"{name}.svg", "script": "scripts/research/rt_charts.py",
               "inputs": {str(INPUT): hashlib.sha256((ROOT / INPUT).read_bytes()).hexdigest()},
               "note": note, "git_commit": g.commit, "git_dirty": g.dirty}  # fmt: skip
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    def rng(r: dict) -> tuple[float, float | None, float | None]:  # type: ignore[type-arg]
        x = r["range"]
        if isinstance(x, dict):
            return x["ratio"], x["lo"], x["hi"]
        return float(x), None, None

    systems = (
        ("c2-robust", "C″-robust", grey),
        ("c2-edit", "C, edited bearings", purple),
        ("cut-ctl", "cut control", orange),
        ("cut-hard", "hardened cut control", green),
    )
    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
        for ax, (cond, title) in zip(
            axes, (("off", "clean bearings"), ("all-central", "primary errors")), strict=True
        ):
            for i, (key, label, colour) in enumerate(systems):
                shown = False
                for j, seed in enumerate((373, 374, 375)):
                    rows = [
                        r
                        for r in s["against_T0"]
                        if r["system"] == key and r["condition"] == cond and r["seed"] == seed
                    ]
                    if not rows:
                        continue
                    v, lo, hi = rng(rows[0])
                    x = j + (i - 1.5) * 0.18
                    ax.bar(x, v, 0.18, color=colour, label=None if shown else label)
                    shown = True
                    if lo is not None:
                        ax.vlines(x, lo, hi, color="black", lw=1.0)
            ax.axhline(1.0, color="black", lw=0.8)
            ax.set_xticks(
                range(3), ["seed 373\n(spec 039)", "seed 374\n(spec 040)", "seed 375\n(spec 041)"]
            )
            ax.set_title(title)
            ax.set_ylim(0, 2.4)
        axes[0].set_ylabel("range error ÷ solve told true times")
        axes[0].legend(frameon=False, loc="upper left", fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "vs-t0.svg")
        plt.close(fig)
        side("vs-t0", "Registered test figures, 500 engagements a seed. Seed 373's are derived "
             "as a quotient of geometric means and have no interval.")  # fmt: skip

        q = s["quiet"]

        def val(spec: str, system: str, cond: str) -> float | None:
            r = [
                x["rate"]
                for x in q
                if x["spec"] == spec and x["system"] == system and x["condition"] == cond
            ]
            return r[0] if r else None

        panels = (
            ("registered test, seed 375 (spec 041)", "041",
             (("off", "clean"), ("out-central", "outliers"), ("corr-central", "correlated"),
              ("all-central", "primary")),
             (("c2", "C″", grey), ("cut-ctl", "cut control", orange),
              ("cut-hard", "hardened cut control", green))),
            ("development, spent seeds 321 + 375 (spec 042)", "042",
             (("off", "clean"), ("out-central", "outliers"), ("corr-central", "correlated"),
              ("bias-central", "slow\nbias"), ("sigma-central", "untold\nsd"),
              ("all-central", "primary"), ("cbs-central", "primary,\nno outliers")),
             (("cut-ctl", "cut control", orange), ("cut-hard", "hardened cut control", green),
              ("cut-gate (step 2)", "spec 042 gate, step 2", purple))),
        )  # fmt: skip
        fig, axes = plt.subplots(
            1, 2, figsize=(12, 3.9), sharey=True, gridspec_kw={"width_ratios": [4, 7]}
        )
        for ax, (title, spec, conds, series) in zip(axes, panels, strict=True):
            x = np.arange(len(conds))
            for i, (key, label, colour) in enumerate(series):
                vs = [val(spec, key, c) or 0.0 for c, _ in conds]
                ax.bar(x + (i - 1) * 0.27, vs, 0.27, color=colour, label=label)
            ax.set_xticks(x, [n for _, n in conds])
            ax.set_title(title, fontsize=10)
            ax.set_ylim(0, 1)
            ax.legend(frameon=False, loc="upper left", fontsize=8)
        axes[0].set_ylabel("share of quiet targets given\na false manoeuvre")
        fig.tight_layout()
        fig.savefig(out / "quiet.svg")
        plt.close(fig)
        side("quiet", "Left: registered test figures on seed 375 (297 engagements a condition). "
             "Right: spec 042's development figures on spent seeds 321 and 375 (297 to 594), "
             "not test results.")  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
