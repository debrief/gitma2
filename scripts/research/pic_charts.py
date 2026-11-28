"""Spec 039 slides: the test record in three SVG charts, from committed JSON only.

    uv run python scripts/research/pic_charts.py --out-dir site/static/img/2026-11-29-prior-informed-control

* ``systems.svg``: C″-robust ÷ each system in range, in distribution, clean and primary.
* ``by-split.svg``: C″-robust ÷ the cut control and ÷ the regressor on the six split and
  condition pairs.
* ``by-bound.svg``: the cut control ÷ the regressor, and the told-truth solve ÷ its
  prior-informed read-out, by thirds of the range bound.

Inputs: ``experiments/20261129-pic/runs/<split>/<condition>/decomp.json`` (``pairs``). Writes
``<fig>.svg.json`` beside each figure naming the inputs' digests and the commit.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REC = Path("experiments/20261129-pic")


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
    paths = sorted((ROOT / REC).glob("runs/*/*/decomp.json"))
    runs: dict[tuple[str, str], dict[str, Any]] = {
        (p.parts[-3], p.parts[-2]): json.loads(p.read_text())["pairs"] for p in paths
    }
    inputs = [p.relative_to(ROOT) for p in paths]
    green, orange, purple, grey = ESTIMATORS[0], ESTIMATORS[1], ESTIMATORS[2], ESTIMATORS[3]

    def side(name: str, note: str) -> None:
        (out / f"{name}.svg.json").write_text(
            json.dumps(
                {
                    "figure": f"{name}.svg",
                    "script": "scripts/research/pic_charts.py",
                    "inputs": {
                        str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in inputs
                    },
                    "note": note,
                    "git_commit": g.commit,
                    "git_dirty": g.dirty,
                },
                indent=1,
            )
            + "\n"
        )

    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
        names = [
            ("fine-tuned regressor", "c2-robust/fine_tuned", green),
            ("solve told the true\nmanoeuvre times (oracle)", "c2-robust/robust-true", purple),
            ("time-late control cut\nat the row (causal)", "c2-robust/cut-ctl", orange),
            ("C″ with the range\nand speed prior", "c2-robust/c2-prior", grey),
        ]
        for ax, cond, title in zip(
            axes, ("off", "all-central"), ("clean bearings", "primary mismatch"), strict=True
        ):
            r = runs[("in", cond)]["all"]
            y = np.arange(len(names))[::-1]
            for yi, (_label, key, colour) in zip(y, names, strict=True):
                x = r[key]["range"]
                ax.barh(yi, x["ratio"], color=colour, height=0.6)
                ax.plot([x["lo"], x["hi"]], [yi, yi], color="black", lw=1.2)
            ax.set_yticks(y, [n for n, _, _ in names])
            ax.axvline(1.0, color="black", lw=0.8)
            ax.set_title(title)
            ax.set_xlabel("C″-robust ÷ system, range error (above 1: better than C″)")
        fig.tight_layout()
        fig.savefig(out / "systems.svg")
        plt.close(fig)
        side("systems", "Paired per engagement, 500 engagements of seed 373, 95% intervals.")

        fig, ax = plt.subplots(figsize=(8.5, 3.6))
        keys = [
            ("in", "off", "in distribution\nclean"),
            ("in", "all-central", "in distribution\nmismatch"),
            ("shift", "off", "busier targets\nclean"),
            ("shift", "all-central", "busier targets\nmismatch"),
            ("far", "off", "far ranges\nclean"),
            ("far", "all-central", "far ranges\nmismatch"),
        ]
        for i, (label, key, colour) in enumerate(
            (
                ("cut control", "c2-robust/cut-ctl", orange),
                ("fine-tuned regressor", "c2-robust/fine_tuned", green),
                ("told the true times (oracle)", "c2-robust/robust-true", purple),
            )
        ):
            rs = [runs[(s, c)]["all"][key]["range"] for s, c, _ in keys]
            x = np.arange(len(keys)) + (i - 1) * 0.27
            ax.bar(
                x,
                [r["ratio"] for r in rs],
                0.27,
                yerr=[[r["ratio"] - r["lo"] for r in rs], [r["hi"] - r["ratio"] for r in rs]],
                label=label,
                color=colour,
                capsize=2,
            )
        ax.axhline(1.0, color="black", lw=0.8)
        ax.set_xticks(range(len(keys)), [k[2] for k in keys], fontsize=8)
        ax.set_ylabel("C″-robust ÷ system, range")
        ax.legend(fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False)
        fig.tight_layout()
        fig.savefig(out / "by-split.svg")
        plt.close(fig)
        side("by-split", "Each system against the standing C″-robust on the six pairs scored.")

        fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
        thirds = ["tight", "middle", "loose"]
        for ax, key, title in (
            (axes[0], "cut-ctl/fine_tuned", "cut control ÷ regressor\n(above 1: regressor better)"),
            (
                axes[1],
                "robust-true/true-prior",
                "told-truth solve ÷ the same with the prior\n(above 1: the prior helps)",
            ),
        ):
            for i, (cond, label, colour) in enumerate(
                (("off", "clean", grey), ("all-central", "primary mismatch", green))
            ):
                rs = [b[key]["range"] for b in runs[("in", cond)]["by_range_bound_third"]]
                x = np.arange(3) + (i - 0.5) * 0.35
                ax.bar(
                    x,
                    [r["ratio"] for r in rs],
                    0.35,
                    yerr=[[r["ratio"] - r["lo"] for r in rs], [r["hi"] - r["ratio"] for r in rs]],
                    label=label,
                    color=colour,
                    capsize=2,
                )
            ax.axhline(1.0, color="black", lw=0.8)
            ax.set_xticks(range(3), thirds)
            ax.set_xlabel("third of the range bound")
            ax.set_title(title, fontsize=10)
        axes[0].legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(out / "by-bound.svg")
        plt.close(fig)
        side("by-bound", "In distribution, by how tightly the bearings determine range.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
