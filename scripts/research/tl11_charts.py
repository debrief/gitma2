"""Spec 042 slides: two SVG charts from the committed development record only.

    uv run python scripts/research/tl11_charts.py --out-dir site/static/img/2026-12-01-ctl-v2

* ``ratios.svg``: ``ctl`` ÷ ``ctl v2`` in range, course and speed by split, with 95% period
  bootstrap intervals (above 1: ``ctl v2`` better).
* ``repairs.svg``: ``ctl`` ÷ system in course on held course and wild bearings, one bar per
  repair alone (the integrated evidence carries the effect).

Input: ``experiments/20261130-tl11-dev/summary.json``. Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = Path("experiments/20261130-tl11-dev/summary.json")
SPLITS = {"man2": "Annex B", "shift": "busier", "quiet": "held course",
          "man2-out": "wild bearings", "man2-corr": "correlated"}  # fmt: skip
COLORS = {"range": "#1f77b4", "course": "#d62728", "speed": "#2ca02c"}


def _sidecar(path: Path, what: str) -> None:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT)
    digest = hashlib.sha256((ROOT / SUMMARY).read_bytes()).hexdigest()
    side = {"figure": path.name, "what": what, "script": "scripts/research/tl11_charts.py",
            "commit": commit.stdout.strip(), "inputs": {str(SUMMARY): digest}}  # fmt: skip
    path.with_suffix(".svg.json").write_text(json.dumps(side, indent=1) + "\n")


def main(argv: list[str] | None = None) -> int:
    import matplotlib

    matplotlib.use("svg")
    import matplotlib.pyplot as plt

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams["svg.hashsalt"] = "tl11"
    s = json.loads((ROOT / SUMMARY).read_text())["splits"]

    fig, ax = plt.subplots(figsize=(8, 3.6))
    for j, q in enumerate(("range", "course", "speed")):
        for i, sp in enumerate(SPLITS):
            d = s[sp]["systems"]["ctl-v2"]["ctl_over_system"][q]
            x = i + (j - 1) * 0.22
            ax.errorbar(x, d["geometric_mean"], yerr=[[d["geometric_mean"] - d["lo"]],
                        [d["hi"] - d["geometric_mean"]]], fmt="o", color=COLORS[q],
                        label=q if i == 0 else None, capsize=3)  # fmt: skip
    ax.axhline(1.0, color="#777", lw=1)
    ax.set_yscale("log")
    ax.set_xticks(range(len(SPLITS)), list(SPLITS.values()))
    ax.set_ylabel("ctl ÷ ctl v2 (above 1: v2 better)")
    ax.legend(frameon=False, ncol=3, loc="upper right")
    fig.tight_layout()
    p = out / "ratios.svg"
    fig.savefig(p, metadata={"Date": None})
    _sidecar(p, "ctl ÷ ctl v2 by split, 95% period bootstrap, seed 341, 48 periods a split")

    systems = ["quad", "quad+both", "quad+speed", "short", "start", "tail", "ctl-v2"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for k, (sp, col) in enumerate((("quiet", "#9467bd"), ("man2-out", "#ff7f0e"))):
        for i, sy in enumerate(systems):
            d = s[sp]["systems"][sy]["ctl_over_system"]["course"]
            x = i + (k - 0.5) * 0.3
            ax.errorbar(x, d["geometric_mean"], yerr=[[d["geometric_mean"] - d["lo"]],
                        [d["hi"] - d["geometric_mean"]]], fmt="s", color=col,
                        label=SPLITS[sp] if i == 0 else None, capsize=3)  # fmt: skip
    ax.axhline(1.0, color="#777", lw=1)
    ax.set_yscale("log")
    ax.set_xticks(range(len(systems)), systems)
    ax.set_ylabel("ctl ÷ system, course")
    ax.legend(frameon=False, loc="lower left")
    fig.tight_layout()
    p = out / "repairs.svg"
    fig.savefig(p, metadata={"Date": None})
    _sidecar(p, "ctl ÷ each repair in course, held course and wild bearings, seed 341")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
