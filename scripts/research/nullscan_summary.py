"""Table from ``nullscan_dev.py`` outputs (research note 16, follow-on B).

uv run python scripts/research/nullscan_summary.py <split.json>... > tables.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

RULES = ("top", "ctl-d1", "ctl-d5", "null-0.2", "null-0.1", "null-0.05", "null-0.02", "null-0.01")


def boot(x: np.ndarray, y: np.ndarray, seed: int = 0) -> tuple[float, float, float]:
    """Geometric mean of x / y over periods with a 95% period-bootstrap interval."""
    d = np.log(np.maximum(x, 1e-4)) - np.log(np.maximum(y, 1e-4))
    rng = np.random.default_rng(seed)
    b = [float(np.mean(rng.choice(d, d.size))) for _ in range(2000)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return float(np.exp(d.mean())), float(np.exp(lo)), float(np.exp(hi))


def table(name: str, d: list[dict]) -> str:  # type: ignore[type-arg]
    n = len(d)
    quiet = [r for r in d if r["true"] == 0]
    one = [r for r in d if r["true"] == 1]
    busy = [r for r in d if r["true"] >= 1]
    base = np.array([r["path"][r["declared"]["ctl-d1"]]["abs_log_range"] for r in d])
    lines = [
        f"### {name} ({n} periods: {len(quiet)} with no true manoeuvre, {len(one)} with one)",
        "",
        "| Rule | Quiet periods given a manoeuvre | One-manoeuvre periods called quiet |"
        " Manoeuvres invented | Manoeuvres missed (of true) | History right |"
        " Median abs log range error | Control ÷ rule in range error (paired) | Twice as bad / twice as good |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    total_true = sum(r["true"] for r in d)
    for rule in RULES:
        pick = [r["path"][r["declared"][rule]] for r in d]
        fq = (
            np.mean([r["path"][r["declared"][rule]]["manoeuvres"] > 0 for r in quiet])
            if quiet
            else float("nan")
        )
        oq = (
            np.mean([r["path"][r["declared"][rule]]["manoeuvres"] == 0 for r in one])
            if one
            else float("nan")
        )
        inv = sum(x["invented"] for x in pick)
        mis = sum(x["missed"] for x in pick)
        right = np.mean([x["invented"] == 0 and x["missed"] == 0 for x in pick])
        err = np.array([x["abs_log_range"] for x in pick])
        g, lo, hi = boot(base, err)
        ratio = np.maximum(err, 1e-4) / np.maximum(base, 1e-4)
        lines.append(
            f"| {rule} | {fq:.3f} | {oq:.3f} | {inv} | {mis} ({mis / max(total_true, 1):.2f}) |"
            f" {right:.2f} | {np.median(err):.3f} | {g:.3f} [{lo:.3f}, {hi:.3f}] |"
            f" {np.mean(ratio > 2):.2f} / {np.mean(ratio < 0.5):.2f} |"
        )
    _ = busy
    return "\n".join(lines) + "\n"


def main() -> None:
    for f in sys.argv[1:]:
        print(table(Path(f).stem, json.loads(Path(f).read_text())))


if __name__ == "__main__":
    main()
