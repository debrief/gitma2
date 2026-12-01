"""Tables from ``ghost_audit.py`` outputs (research note 16, follow-on A2).

uv run python scripts/research/ghost_audit_summary.py <audit.json>... > tables.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np


def _q(x: list[float]) -> str:
    if not x:
        return "none"
    a = np.percentile(np.array(x, dtype=float), [25, 50, 75])
    return f"{a[1]:.2f} [{a[0]:.2f}, {a[2]:.2f}]"


def table(name: str, d: list[dict]) -> str:  # type: ignore[type-arg]
    n = len(d)
    right = [r for r in d if r["right"]]
    wrong = [r for r in d if not r["right"]]
    inv = [(r, m) for r in d for m in r["invented"]]
    near = sum(m["near"] for _, m in inv)
    chance = sum(r["near_share"] for r, _ in inv)
    var = sum(r["near_share"] * (1 - r["near_share"]) for r, _ in inv)
    z = (near - chance) / np.sqrt(var) if var > 0 else float("nan")
    tru = [a for r in d for a in r["true_at_own_turn"]]
    mis = [a for r in d for a in r["missed_at_own_turn"]]
    cos = [
        m["cos_to_ghost_step"] for _, m in inv if m["near"] and np.isfinite(m["cos_to_ghost_step"])
    ]
    size = [m["size_over_ghost_step"] for _, m in inv if m["near"]]
    with_inv = [r for r in d if r["invented"]]
    with_near = [r for r in d if any(m["near"] for m in r["invented"])]
    with_far = [r for r in with_inv if not any(m["near"] for m in r["invented"])]

    def ab(rs: list[dict]) -> list[float]:  # type: ignore[type-arg]
        return [abs(float(np.log(r["lambda"]))) for r in rs]

    def gl(rs: list[dict]) -> list[float]:  # type: ignore[type-arg]
        return [r["log_range_iqr"] / max(abs(float(np.log(r["lambda"]))), 1e-9) for r in rs]

    lines = [
        f"### {name} ({n} periods)",
        "",
        "| Quantity | Value |",
        "| --- | --- |",
        f"| Declared history right (every manoeuvre paired within 120 s) | {len(right)} of {n} ({len(right) / n:.2f}) |",
        f"| Periods with an invented manoeuvre | {len(with_inv)} |",
        f"| Invented manoeuvres | {len(inv)} |",
        f"| ... within 120 s of an ownship turn | {near} ({near / max(len(inv), 1):.2f}) |",
        f"| ... expected by chance (each period's share of time near a turn) | {chance:.1f} ({chance / max(len(inv), 1):.2f}); z = {z:.1f} |",
        f"| True manoeuvres within 120 s of an ownship turn | {sum(tru)} of {len(tru)} ({sum(tru) / max(len(tru), 1):.2f}) |",
        f"| Missed manoeuvres within 120 s of an ownship turn | {sum(mis)} of {len(mis)} ({sum(mis) / max(len(mis), 1):.2f}) |",
        f"| abs log range factor, right histories: median [quartiles] | {_q(ab(right))} |",
        f"| abs log range factor, wrong histories | {_q(ab(wrong))} |",
        f"| abs log range factor, periods with an invented manoeuvre at an ownship turn | {_q(ab(with_near))} |",
        f"| abs log range factor, periods with invented manoeuvres elsewhere only | {_q(ab(with_far))} |",
        f"| Spread of the range factor along the period over its size (0 for an exact ghost), wrong histories | {_q(gl(wrong))} |",
        f"| ... periods with an invented manoeuvre at an ownship turn | {_q(gl(with_near))} |",
        f"| Invented at an ownship turn: cosine between its velocity step and the ghost's (1 − λ)Δv_O | {_q(cos)}; {sum(c > 0.7 for c in cos)} of {len(cos)} above 0.7, {sum(c < -0.7 for c in cos)} below −0.7 |",
        f"| ... its size over the ghost's | {_q(size)} |",
        "",
        "| Ownship turns in the period | Periods | Median abs log range error | History right | Invented manoeuvres a period |",
        "| --- | --- | --- | --- | --- |",
    ]
    for k in (0, 1, 2):
        rs = [r for r in d if r["own_turns"] == k]
        if rs:
            lines.append(
                f"| {k} | {len(rs)} | {np.median([r['abs_log_range_median'] for r in rs]):.3f} |"
                f" {np.mean([r['right'] for r in rs]):.2f} |"
                f" {np.mean([len(r['invented']) for r in rs]):.2f} |"
            )
    sig = [
        r
        for r in d
        if any(m["near"] and m.get("cos_to_ghost_step", 0.0) > 0.7 for m in r["invented"])
    ]
    tot = sum(r["abs_log_range_median"] for r in d)
    lines += [
        "",
        f"Periods with the ghost's signature (an invented manoeuvre at an ownship turn, cosine"
        f" above 0.7): {len(sig)} of {n}; they carry"
        f" {sum(r['abs_log_range_median'] for r in sig) / tot:.2f} of the summed abs log range"
        f" error.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    for f in sys.argv[1:]:
        print(table(Path(f).stem, json.loads(Path(f).read_text())))


if __name__ == "__main__":
    main()
