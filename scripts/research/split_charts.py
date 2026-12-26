"""Spec 055: the slides' two figures, from the committed records of seed 412.

python scripts/research/split_charts.py --out-dir site/static/img/2026-12-23-leg-splitter
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

RECORD = Path("experiments/20261223-splitter-fresh")
INK, SOFT, BLUE, ORANGE, GRID = "#191919", "#666666", "#257de0", "#f47230", "#e4e4e4"
FONT = 'font-family="system-ui, sans-serif"'
SYSTEMS = (("joined", "Joined legs (the display before)"), ("ctl", "ctl (standing control)"),
           ("search", "Search alone"), ("search+net", "Search + learned model (built)"))  # fmt: skip
LEADS = ("0 to 1", "1 to 3", "3 to 5", "5 to 10", "over 10")


def text(x: float, y: float, s: str, size: int = 13, fill: str = INK, anchor: str = "start",
         weight: int = 400) -> str:  # fmt: skip
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" {FONT} '
            f'text-anchor="{anchor}" font-weight="{weight}">{s}</text>')  # fmt: skip


def bar(x: float, y: float, w: float, h: float, fill: str) -> str:
    r = min(4.0, w / 2, h / 2)
    return (f'<path d="M{x:.1f},{y:.1f}h{w - r:.1f}q{r},0 {r},{r}v{h - 2 * r:.1f}q0,{r} -{r},{r}'
            f'h-{w - r:.1f}z" fill="{fill}"/>')  # fmt: skip


def svg(w: int, h: int, title: str, body: list[str]) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{title}"><rect width="{w}" height="{h}" fill="#ffffff"/>'
            + "".join(body) + "</svg>\n")  # fmt: skip


def splitters() -> str:
    s = json.loads((RECORD / "summary.json").read_text())["splits"]["man2L"]
    title = "Turns found and invented on 250 fresh periods, bearings lost around own turns"
    out = [text(16, 26, title, 15, weight=600)]
    true = s["ctl"]["turns"]["120.0"]["true"]
    for x0, key, name, colour, top in ((255, "found", f"Found, of {true}", BLUE, true),
                                       (640, "invented", "Invented", ORANGE, true)):  # fmt: skip
        out.append(text(x0, 54, name, 13, SOFT, weight=600))
        out.append(f'<path d="M{x0},62V246" stroke="{GRID}"/>')
        for i, (k, label) in enumerate(SYSTEMS):
            y = 72 + 44 * i
            v = s[k]["turns"]["120.0"][key]
            if key == "found":
                out.append(text(245, y + 18, label, 13, anchor="end",
                                weight=600 if k == "search+net" else 400))  # fmt: skip
            out.append(bar(x0, y, 290 * v / top, 26, colour))
            out.append(text(x0 + 290 * v / top + 7, y + 18, str(v), 13))
    out.append(text(16, 270, "Seed 412, scored once; a turn is found within 2 minutes.", 12, SOFT))
    return svg(960, 284, title, out)


def doubt() -> str:
    rows = {}
    for line in (RECORD / "turn-doubt.md").read_text().splitlines():
        c = [x.strip() for x in line.strip("|").split("|")]
        got = [re.fullmatch(r"(\d+) of (\d+)", x) for x in c[1:6]]
        if len(c) == 7 and all(got):
            rows[c[0]] = [(int(m[1]), int(m[2])) for m in got if m]
    title = "Share of stated turns that are real, by how far ahead the history with the turn is"
    out = [text(16, 26, title, 15, weight=600)]
    picked = (
        ("Annex B, bearings lost in and after own turns", "Bearings lost, otherwise clean"),
        ("Annex B, all four errors", "All four bearing errors"),
    )
    for p, (key, name) in enumerate(picked):
        x0 = 60 + 460 * p
        out.append(text(x0, 56, name, 13, SOFT, weight=600))
        for g in (0, 50, 100):
            y = 240 - 1.5 * g
            out.append(f'<path d="M{x0},{y}h390" stroke="{GRID}"/>')
            out.append(text(x0 - 6, y + 4, f"{g}%", 11, SOFT, "end"))
        out.append(f'<path d="M{x0 + 234},74V240" stroke="{INK}" stroke-dasharray="4 3"/>')
        out.append(text(x0 + 228, 84, "cannot tell", 12, SOFT, "end"))
        for i, (real, n) in enumerate(rows[key]):
            x, h = x0 + 16 + 78 * i, 150 * real / n
            out.append(f'<path d="M{x},240v-{h - 4:.1f}q0,-4 4,-4h38q4,0 4,4v{h - 4:.1f}z" '
                       f'fill="{BLUE}"/>')  # fmt: skip
            out.append(text(x + 23, 234 - h, f"{real} of {n}", 11, anchor="middle"))
            out.append(text(x + 23, 257, LEADS[i], 11, SOFT, "middle"))
        out.append(text(x0 + 195, 276, "lead over the best history without the turn", 12, SOFT,
                        "middle"))  # fmt: skip
    return svg(960, 290, title, out)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--out-dir", required=True)
    out = Path(a.parse_args().out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, make, src in (("splitters", splitters, "summary.json"),
                            ("doubt", doubt, "turn-doubt.md")):  # fmt: skip
        (out / f"{name}.svg").write_text(make())
        digest = hashlib.sha256((RECORD / src).read_bytes()).hexdigest()
        side = {"script": "scripts/research/split_charts.py", "source": str(RECORD / src),
                "source_sha256": digest}  # fmt: skip
        (out / f"{name}.svg.json").write_text(json.dumps(side, indent=2) + "\n")


if __name__ == "__main__":
    main()
