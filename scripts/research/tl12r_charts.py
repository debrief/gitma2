"""Spec 045 slides: two SVG charts from committed development records only.

    uv run python scripts/research/tl12r_charts.py --out-dir site/static/img/2026-12-01-robust-likelihood

* ``variants.svg``: ``ctl`` ÷ each bearing-error variant in range by split, at each variant's
  own declaration (tuned on seed 340), 95% period bootstrap (above 1: the variant is better).
* ``proposer.svg``: ``ctl`` ÷ the learned-proposer systems in range by split (the union of
  starts and the model's start alone), with the model start's median speed-up.

Inputs: ``experiments/20261201-tl12r-dev/summary.json``, ``experiments/20261201-tlp-dev/``.
Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROBUST = Path("experiments/20261201-tl12r-dev/summary.json")
PROP = Path("experiments/20261201-tlp-dev")
SPLITS = {"man2": "Annex B", "quiet": "held course", "man2-corr": "correlated",
          "man2-out": "outliers 2%", "man2-out-harsh": "outliers 5%", "man2-bias": "bias",
          "shift": "busier"}  # fmt: skip
VARIANTS = {"whiten": "#1f77b4", "huber": "#d62728", "bias": "#2ca02c", "all": "#9467bd"}


def _sidecar(path: Path, what: str, inputs: list[Path]) -> None:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT)
    digests = {str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in inputs}
    side = {"figure": path.name, "what": what, "script": "scripts/research/tl12r_charts.py",
            "commit": commit.stdout.strip(), "inputs": digests}  # fmt: skip
    path.with_suffix(".svg.json").write_text(json.dumps(side, indent=1) + "\n")


def _bar(ax, x: float, d: dict, color: str, label: str | None) -> None:  # type: ignore[no-untyped-def]
    g = d["geometric_mean"]
    ax.errorbar(x, g, yerr=[[g - d["lo"]], [d["hi"] - g]], fmt="o", color=color,
                label=label, capsize=3)  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    import matplotlib

    matplotlib.use("svg")
    import matplotlib.pyplot as plt

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams["svg.hashsalt"] = "tl12r"

    s = json.loads((ROOT / ROBUST).read_text())["splits"]
    splits = [k for k in SPLITS if k in s]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for j, (v, col) in enumerate(VARIANTS.items()):
        for i, sp in enumerate(splits):
            d = s[sp]["systems"][v]["own"]["ctl_over_system"]["range"]
            _bar(ax, i + (j - 1.5) * 0.18, d, col, v if i == 0 else None)
    ax.axhline(1.0, color="#777", lw=1)
    ax.axhline(1.05, color="#bbb", lw=1, ls="--")
    ax.set_yscale("log")
    ax.set_xticks(range(len(splits)), [SPLITS[k] for k in splits])
    ax.set_ylabel("ctl ÷ variant, range (above 1: variant better)")
    ax.legend(frameon=False, ncol=4, loc="lower left")
    fig.tight_layout()
    p = out / "variants.svg"
    fig.savefig(p, metadata={"Date": None})
    _sidecar(p, "ctl ÷ bearing-error variants in range at own declarations, seed 341, 48 a split",
             [ROBUST])  # fmt: skip

    ps = json.loads((ROOT / PROP / "summary.json").read_text())["splits"]
    psplits = [k for k in SPLITS if k in ps]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    speed = []
    for i, sp in enumerate(psplits):
        for j, (sy, col, lab) in enumerate((("u-s1", "#1f77b4", "ctl's starts + model start"),
                                            ("m-s1", "#ff7f0e", "model start alone"))):  # fmt: skip
            d = ps[sp]["systems"][sy]["ctl_over_system"]["range"]
            _bar(ax, i + (j - 0.5) * 0.25, d, col, lab if i == 0 else None)
        recs = json.loads((ROOT / PROP / f"{sp}.periods.json").read_text())
        speed.append(statistics.median(r["systems"]["ctl"]["seconds"]
                     / max(r["systems"]["m-s1"]["seconds"], 0.1) for r in recs))  # fmt: skip
    ax.axhline(1.0, color="#777", lw=1)
    ax.set_yscale("log")
    ax.set_xticks(range(len(psplits)),
                  [f"{SPLITS[k]}\n{v:.1f}× faster" for k, v in zip(psplits, speed, strict=True)])  # fmt: skip
    ax.set_ylabel("ctl ÷ system, range")
    ax.legend(frameon=False, ncol=2, loc="lower left")
    fig.tight_layout()
    p = out / "proposer.svg"
    fig.savefig(p, metadata={"Date": None})
    _sidecar(p, "ctl ÷ learned-proposer systems in range, seed 341, 48 a split",
             [PROP / "summary.json", *(PROP / f"{k}.periods.json" for k in psplits)])  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
