"""The time-late programme's slides: two SVG charts from the synthesis summary only.

    uv run python scripts/research/tl_programme_charts.py --out-dir site/static/img/2026-12-02-time-late-programme

* ``forest.svg``: each challenger against what it had to beat, in range, as standing ÷
  challenger (above 1: the challenger is better), with period-bootstrap intervals. Steps a, b and
  d are development on spent seed 341.
* ``coverage.svg``: spec 046's stated 90% intervals on its test seed, coverage by split and
  quantity against the registered band 0.85 to 0.95.

Input: ``experiments/20261202-tl-programme/summary.json``. Writes ``<fig>.svg.json`` beside each.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
INPUT = Path("experiments/20261202-tl-programme/summary.json")
SPLIT = {"man2": "Annex B", "shift": "shifted prior", "quiet": "held course",
         "man2-corr": "correlated", "man2-out": "outliers 2%", "man2-bias": "slow bias"}  # fmt: skip


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker

    from tma2.data.provenance import read_git_provenance
    from tma2.report.plots import ESTIMATORS, STYLE

    g = read_git_provenance()  # before writing anything
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    s = json.loads((ROOT / INPUT).read_text())
    plt.rcParams.update(STYLE)

    def side(name: str, note: str) -> None:
        doc = {"figure": f"{name}.svg", "script": "scripts/research/tl_programme_charts.py",
               "inputs": {str(INPUT): hashlib.sha256((ROOT / INPUT).read_bytes()).hexdigest()},
               "note": note, "git_commit": g.commit, "git_dirty": g.dirty}  # fmt: skip
        (out / f"{name}.svg.json").write_text(json.dumps(doc, indent=1) + "\n")

    def gm(x: dict[str, Any]) -> tuple[float, float, float]:
        return x["geometric_mean"], x["lo"], x["hi"]

    def ad(x: dict[str, Any]) -> tuple[float, float, float]:
        return x["ratio"], x["ci"][0], x["ci"][1]

    rows: list[tuple[str, str, tuple[float, float, float]]] = []
    for sp in ("man2", "quiet", "man2-out"):
        rows.append(("a", f"ctl ÷ ctl v2, {SPLIT[sp]}", gm(s["a"][sp]["range"])))
    for v, sp in (("whiten", "man2-corr"), ("huber", "man2-out"), ("bias", "man2-bias"),
                  ("bias", "quiet")):  # fmt: skip
        rows.append(("b", f"ctl ÷ {v}, {SPLIT[sp]}", gm(s["b"][sp][v])))
    for sp in ("man2", "shift"):
        rows.append(("b", f"ctl ÷ with the model's start, {SPLIT[sp]}", gm(s["p"][sp]["union"])))
    for sp in ("man2", "shift", "man2-corr"):
        r = s["d-advice"][sp]
        rows.append(("d", f"lead-lag ÷ advice, {SPLIT[sp]}", ad(r["lead-lag/advice-turn"])))
        rows.append(("d", f"hold ÷ advice, {SPLIT[sp]}", ad(r["hold/advice-full"])))
    colour = {"a": ESTIMATORS[0], "b": ESTIMATORS[1], "d": ESTIMATORS[2]}
    fig, ax = plt.subplots(figsize=(7.2, 0.32 * len(rows) + 1.0))
    for i, (step, _label, (m, lo, hi)) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot([lo, hi], [y, y], color=colour[step], lw=2)
        ax.plot([m], [y], "o", color=colour[step], ms=5)
    ax.axvline(1.0, color="#333333", lw=0.8)
    ax.set_xscale("log")
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xticks([0.4, 0.6, 0.8, 1.0, 1.25, 1.6, 2.2])
    ax.set_xticklabels(["0.4", "0.6", "0.8", "1", "1.25", "1.6", "2.2"])
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"({st}) {lb}" for st, lb, _ in reversed(rows)], fontsize=8)
    ax.set_xlabel("standing ÷ challenger, range error (above 1: challenger better)")
    ax.set_title("No challenger is shown better in range (development, seed 341)",
                 fontsize=10)  # fmt: skip
    fig.tight_layout()
    fig.savefig(out / "forest.svg")
    plt.close(fig)
    side("forest", "Steps a, b and d: geometric means of per-period ratios, period bootstrap 95%.")

    splits = [sp for sp in ("man2", "quiet", "shift", "man2-corr", "man2-out", "man2-bias")
              if sp in s["c"]]  # fmt: skip
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ax.axhspan(0.85, 0.95, color="#dddddd", zorder=0)
    for j, (q, c) in enumerate(zip(("range", "course", "speed"), ESTIMATORS[:3], strict=True)):
        for i, sp in enumerate(splits):
            m, lo, hi = s["c"][sp]["coverage"][q]
            x = i + (j - 1) * 0.22
            ax.plot([x, x], [lo, hi], color=c, lw=2)
            ax.plot([x], [m], "o", color=c, ms=4, label=q if i == 0 else None)
    ax.set_xticks(range(len(splits)))
    ax.set_xticklabels([SPLIT[sp] for sp in splits], fontsize=8)
    ax.set_ylabel("coverage of the stated 90% interval")
    ax.set_title("Spec 046, test seed 381: Annex B decides, the rest are reported", fontsize=10)
    ax.legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(out / "coverage.svg")
    plt.close(fig)
    side("coverage", "Grey band: the registered 0.85 to 0.95; period bootstrap 95% intervals.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
