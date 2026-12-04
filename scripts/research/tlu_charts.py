"""Spec 046 slides: two SVG charts from the committed test record only.

    uv run python scripts/research/tlu_charts.py --out-dir site/static/img/2026-12-01-showable-uncertainty

* ``coverage.svg``: coverage of the stated 90% interval (range ratio, course, speed) with the
  period-bootstrap 95% interval, on Annex B, its thirds of the bound, declared history right and
  wrong, and the reported splits; the registered band [0.85, 0.95] shaded.
* ``history.svg``: stated probability that the declared history is right against how often it
  is (Annex B, five equal-count bins; and by true manoeuvre count).

Input: ``experiments/20261201-tlu/summary.json``. Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REC = Path("experiments/20261201-tlu/summary.json")
COLS = {"range": "#1f77b4", "course": "#d62728", "speed": "#2ca02c"}
SPLITS = {"quiet": "quiet", "shift": "shifted prior", "man2-corr": "correlated",
          "man2-out": "outliers", "man2-bias": "bias"}  # fmt: skip


def _sidecar(path: Path, what: str) -> None:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT)
    side = {"figure": path.name, "what": what, "script": "scripts/research/tlu_charts.py",
            "commit": commit.stdout.strip(),
            "inputs": {str(REC): hashlib.sha256((ROOT / REC).read_bytes()).hexdigest()}}  # fmt: skip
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
    plt.rcParams["svg.hashsalt"] = "tlu"
    s = json.loads((ROOT / REC).read_text())["splits"]
    m = s["man2"]["statement"]
    groups = [("Annex B", m["intervals"]), ("tight", m["by_bound"]["tight"]),
              ("middle", m["by_bound"]["middle"]), ("loose", m["by_bound"]["loose"]),
              ("history right", m["declared_right"]), ("history wrong", m["declared_wrong"])]  # fmt: skip
    groups += [(lab, s[k]["statement"]["intervals"]) for k, lab in SPLITS.items() if k in s]
    fig, ax = plt.subplots(figsize=(10, 3.9))
    ax.axhspan(0.85, 0.95, color="#eee", zorder=0)
    for i, (_lab, g) in enumerate(groups):
        for j, (q, col) in enumerate(COLS.items()):
            v = g[q]
            lo, hi = v["coverage_ci"]
            ax.errorbar(i + (j - 1) * 0.22, v["coverage"], yerr=[[v["coverage"] - lo], [hi - v["coverage"]]],
                        fmt="o", color=col, capsize=2, label=q if i == 0 else None)  # fmt: skip
    ax.axvline(5.5, color="#bbb", lw=1, ls=":")
    ax.set_xticks(range(len(groups)), [g[0] for g in groups], rotation=30, ha="right")
    ax.set_ylabel("coverage of stated 90%")
    ax.set_ylim(0.7, 1.0)
    ax.legend(frameon=False, ncol=3, loc="lower left")
    fig.tight_layout()
    p = out / "coverage.svg"
    fig.savefig(p, metadata={"Date": None})
    _sidecar(p, "coverage of the stated 90% interval by slice and split, test seed 381")

    h = m["history"]
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.6))
    ax = axs[0]
    ax.plot([0, 1], [0, 1], color="#999", lw=1)
    ax.plot([b["stated"] for b in h["bins"]], [b["hit"] for b in h["bins"]], "o-", color="#1f77b4")
    ax.set_xlabel("stated probability declared history is right")
    ax.set_ylabel("observed rate right")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_title("Annex B, five bins of 80 periods", fontsize=10)
    ax = axs[1]
    ks = sorted(h["by_true_manoeuvres"])
    x = range(len(ks))
    ax.plot(
        x, [h["by_true_manoeuvres"][k]["stated"] for k in ks], "o-", color="#ff7f0e", label="stated"
    )
    ax.plot(
        x, [h["by_true_manoeuvres"][k]["right"] for k in ks], "s-", color="#1f77b4", label="right"
    )
    ax.set_xticks(
        list(x),
        [("3+" if k == "3" else k) + f"\n(n={h['by_true_manoeuvres'][k]['n']})" for k in ks],
    )
    ax.set_xlabel("true manoeuvres in the period")
    ax.set_ylim(0, 1)
    ax.legend(frameon=False)
    ax.set_title("by true manoeuvre count", fontsize=10)
    fig.tight_layout()
    p = out / "history.svg"
    fig.savefig(p, metadata={"Date": None})
    _sidecar(p, "history probability reliability, Annex B, test seed 381")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
