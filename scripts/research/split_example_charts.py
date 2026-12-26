"""Spec 055: the slides' worked examples, a track plot beside a timeline for each period.

python scripts/research/split_example_charts.py --out-dir site/static/img/2026-12-23-leg-splitter
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from split_charts import GRID, INK, ORANGE, SOFT, svg, text

RECORD = Path("experiments/20261223-splitter-examples/examples.json")
OWN, TARGET, NOW, BEFORE = "#1f77b4", "#d62728", "#5b2a86", "#8a8a8a"
W, H = 1000, 560
T0, T1 = 532.0, 984.0  # the timeline's plot area
TITLES = {
    "usual": "A usual gain",
    "loses": "Where it loses to the old splitter",
    "steady": "A steady target given a turn",
    "messy": "All four bearing errors",
}


def unwrap(a: list[float]) -> list[float]:
    out = a[:1]
    for v in a[1:]:
        out.append(out[-1] + (v - out[-1] + 180) % 360 - 180)
    return out


def motion(xy: list[list[float]], dt: float) -> tuple[list[float], list[float]]:
    """Course (degrees, unwrapped) and speed (knots) between successive points."""
    d = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(xy, xy[1:], strict=False)]
    d.append(d[-1])
    course = unwrap([math.degrees(math.atan2(x, y)) % 360 for x, y in d])
    return course, [math.hypot(x, y) / dt * 1.943844 for x, y in d]


def line(pts: list[tuple[float, float]], colour: str, width: float = 2, dash: str = "") -> str:
    d = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}" '
            f'stroke-linejoin="round"{extra}/>')  # fmt: skip


def rect(x: float, y: float, w: float, h: float, fill: str, extra: str = "") -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" {extra}/>'


def own_turns(course: list[float]) -> list[tuple[int, int]]:
    """Runs of rows on which ownship turns faster than 8 degrees a minute (its wander is slower)."""
    out: list[tuple[int, int]] = []
    for i in range(len(course) - 2):
        if abs(course[i + 1] - course[i]) > 2:
            if out and i - out[-1][1] <= 2:
                out[-1] = (out[-1][0], i + 1)
            else:
                out.append((i, i + 1))
    return [(a, b) for a, b in out if b - a > 2]


def track_plot(e: dict[str, Any]) -> list[str]:
    x0, y0, side = 16.0, 78.0, 404.0
    own, tgt = e["own"], [p[:2] for p in e["target"]]
    seen = own + tgt + e["now"]["xy"]
    lo = [min(p[k] for p in seen) for k in (0, 1)]
    hi = [max(p[k] for p in seen) for k in (0, 1)]
    span = 1.08 * max(hi[0] - lo[0], hi[1] - lo[1])
    c = [(lo[k] + hi[k]) / 2 for k in (0, 1)]

    def at(p: list[float]) -> tuple[float, float]:
        return (x0 + side * (0.5 + (p[0] - c[0]) / span), y0 + side * (0.5 - (p[1] - c[1]) / span))

    clip = f'<clipPath id="c-{e["name"]}"><rect x="{x0}" y="{y0}" width="{side}" height="{side}"/></clipPath>'
    out = [clip, rect(x0, y0, side, side, "#fff", f'stroke="{GRID}"'),
           f'<g clip-path="url(#c-{e["name"]})">']  # fmt: skip
    n = len(own)
    for i in range(0, n, max(1, n // 40)):
        if e["valid"][i]:
            (a, b), z = at(own[i]), e["z"][i]
            out.append(line([(a, b), (a + 900 * math.sin(z), b - 900 * math.cos(z))], "#ececec", 1))
    out.append(line([at(p) for p in e["before"]["xy"]], BEFORE, 2, "3 4"))
    out.append(line([at(p) for p in own], OWN, 2.5))
    out.append(line([at(p) for p in tgt], TARGET, 3))
    out.append(line([at(p) for p in e["now"]["xy"]], NOW, 2.5, "8 4"))
    for s in e["truth"]:
        x, y = at(tgt[min(n - 1, round(sum(s) / 2 / e["dt_s"]))])
        out.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#fff" stroke="{TARGET}" stroke-width="2.5"/>'
        )
    for q in e["now"]["turns"]:
        x, y = at(e["now"]["xy"][min(n - 1, round(sum(q["span"]) / 2 / e["dt_s"]))])
        out.append(
            f'<path d="M{x:.1f},{y - 8:.1f}l8,8l-8,8l-8,-8z" fill="{ORANGE}" stroke="#fff"/>'
        )
    for p, colour in ((own[0], OWN), (tgt[0], TARGET)):
        x, y = at(p)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{colour}"/>')
    out.append("</g>")
    km = next(k for k in (10, 5, 2, 1, 0.5) if k * 1000 < 0.4 * span)
    w = side * km * 1000 / span
    out.append(line([(x0 + 12, y0 + side - 12), (x0 + 12 + w, y0 + side - 12)], INK, 2))
    out.append(text(x0 + 12, y0 + side - 18, f"{km:g} km", 13, SOFT))
    # legend, under the plot
    y = y0 + side + 22
    for x, colour, dash, name in ((16, OWN, "", "Ownship"), (112, TARGET, "", "Target, true"),
                                  (232, NOW, "8 4", "New splitter"),
                                  (356, BEFORE, "3 4", "Old")):  # fmt: skip
        out.append(line([(x, y - 4), (x + 24, y - 4)], colour, 2.5, dash))
        out.append(text(x + 29, y, name, 13))
    y += 21
    out.append(
        f'<circle cx="24" cy="{y - 4}" r="5" fill="#fff" stroke="{TARGET}" stroke-width="2.5"/>'
    )
    out.append(text(36, y, "true turn", 13))
    out.append(f'<path d="M124,{y - 12}l8,8l-8,8l-8,-8z" fill="{ORANGE}"/>')
    out.append(text(138, y, "turn the new splitter found", 13))
    out.append(text(320, y, "dot: start", 13, SOFT))
    return out


def timeline(e: dict[str, Any]) -> list[str]:
    n, dt = len(e["own"]), e["dt_s"]
    end = (n - 1) * dt
    own_c, own_v = motion(e["own"], dt)
    tgt_c, _ = motion([p[:2] for p in e["target"]], dt)
    now_c, _ = motion(e["now"]["xy"], dt)
    shift = 360 * round((tgt_c[0] - now_c[0]) / 360)
    now_c = [v + shift for v in now_c]

    seen = [i for i in range(n) if e["valid"][i]]
    z = dict(zip(seen, unwrap([math.degrees(e["z"][i]) % 360 for i in seen]), strict=True))

    def tx(s: float) -> float:
        return T0 + (T1 - T0) * s / end

    out: list[str] = []
    top, foot = 78.0, 530.0
    for a, b in own_turns(own_c):
        out.append(rect(tx(a * dt), top, tx(b * dt) - tx(a * dt), 335, "#e9eef4"))
    for q in e["now"]["turns"]:
        out.append(rect(tx(q["span"][0]), top, tx(q["span"][1]) - tx(q["span"][0]), 335, ORANGE,
                        'opacity="0.22"'))  # fmt: skip
    panels = (
        ("Own course", "°", 60, [([(i, v) for i, v in enumerate(own_c)], OWN, "")], 20),
        ("Own speed", "kt", 40, [([(i, v) for i, v in enumerate(own_v)], OWN, "")], 4),
        ("Bearing", "°", 110, [([(i, v) for i, v in z.items()], INK, "dots")], 10),
        ("Target course", "°", 95, [([(i, v) for i, v in enumerate(tgt_c)], TARGET, ""),
                                    ([(i, v) for i, v in enumerate(now_c)], NOW, "8 4")], 20),
    )  # fmt: skip
    y = top
    for name, unit, h, series, least in panels:
        vals = [v for s, _, _ in series for _, v in s]
        lo, hi = min(vals), max(vals)
        pad = max(0.08 * (hi - lo), (least - (hi - lo)) / 2)
        lo, hi = lo - pad, hi + pad
        out.append(rect(T0, y, T1 - T0, h, "none", f'stroke="{GRID}"'))
        out.append(text(T0 - 8, y + h / 2 + 5, name, 13, anchor="end"))
        fold = 360 if unit == "°" else math.inf
        ends = [
            f"{v % fold:.0f}{unit if unit == '°' else ' ' + unit}" for v in (max(vals), min(vals))
        ]
        if ends[0] != ends[1]:
            out.append(text(T0 - 8, y + 10, ends[0], 11, SOFT, "end"))
            out.append(text(T0 - 8, y + h - 1, ends[1], 11, SOFT, "end"))
        else:
            out.append(text(T0 - 8, y + h - 1, ends[1], 11, SOFT, "end"))
        for s, colour, dash in series:
            pts = [(tx(i * dt), y + h * (hi - v) / (hi - lo)) for i, v in s]
            if dash == "dots":
                out += [
                    f'<circle cx="{a:.1f}" cy="{b:.1f}" r="1.3" fill="{colour}"/>' for a, b in pts
                ]
            else:
                out.append(line(pts, colour, 2, dash))
        y += h + 10
    y = top + 335 + 14
    lanes = (("True turns", TARGET, [(s, s, False) for s in e["truth"]]),
             ("Old splitter", BEFORE, [(s, s, False) for s in e["before"]["spans"]]),
             ("New splitter", ORANGE, [(q["span"], (q["from"], q["to"]), q["doubtful"])
                                       for q in e["now"]["turns"]]))  # fmt: skip
    for name, colour, spans in lanes:
        out.append(line([(T0, y + 8), (T1, y + 8)], GRID, 1))
        out.append(text(T0 - 8, y + 13, name, 13, anchor="end", weight=600))
        for s, wide, doubtful in spans:
            out.append(
                rect(
                    tx(wide[0]),
                    y + 5,
                    max(2, tx(wide[1]) - tx(wide[0])),
                    6,
                    colour,
                    'opacity="0.45"',
                )
            )
            a, b = tx(s[0]), max(tx(s[1]), tx(s[0]) + 4)
            look = f'stroke="{colour}" stroke-width="2" stroke-dasharray="3 2"' if doubtful else ""
            out.append(rect(a, y, b - a, 16, "#fff" if doubtful else colour, look))
            if doubtful:
                out.append(text(b + 4, y + 13, "?", 14, weight=600))
        if not spans:
            out.append(rect(T0 + 2, y, 38, 16, "#fff"))
            out.append(text(T0 + 6, y + 13, "none", 12, SOFT))
        y += 26
    step = 20 if end > 3000 else 10
    for m in range(0, int(end // 60) + 1, step):
        out.append(line([(tx(60 * m), foot - 26), (tx(60 * m), foot - 21)], SOFT, 1))
        out.append(text(tx(60 * m), foot - 7, f"{m} min" if m == 0 else str(m), 12, SOFT, "middle"))
    out.append(text(T1, 552, "Shaded: ownship turning (blue-grey), turn found (orange). Dashed, ?: cannot "
                    "tell from no turn.", 12, SOFT, "end"))  # fmt: skip
    return out


def chart(e: dict[str, Any]) -> str:
    b, a, n = e["before"], e["now"], len(e["truth"])
    title = f"{TITLES[e['name']]}: median range error {100 * a['error']:.1f}% (old splitter "
    title += (f"{100 * b['error']:.1f}%)" if b["error"] < 0.5
              else f"out by a factor of {math.exp(b['error']):.1f})")  # fmt: skip
    count = (f"{n} true turn{'' if n == 1 else 's'}. New: {a['found']} found, {a['invented']} "
             f"invented. Old: {b['found']} found, {b['invented']} invented.")  # fmt: skip
    head = [text(16, 26, title, 17, weight=600), text(16, 48, count, 14),
            text(16, 67, f"Chosen by rule. {e['rule'][0].upper()}{e['rule'][1:]} (of {e['of']} periods).",
                 12, SOFT)]  # fmt: skip
    return svg(W, H, title, head + track_plot(e) + timeline(e))


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--out-dir", required=True)
    out = Path(a.parse_args().out_dir)
    digest = hashlib.sha256(RECORD.read_bytes()).hexdigest()
    for e in json.loads(RECORD.read_text())["examples"]:
        name = f"example-{e['name']}"
        (out / f"{name}.svg").write_text(chart(e))
        side = {"script": "scripts/research/split_example_charts.py", "source": str(RECORD),
                "source_sha256": digest, "period": e["id"], "rule": e["rule"]}  # fmt: skip
        (out / f"{name}.svg.json").write_text(json.dumps(side, indent=2) + "\n")


if __name__ == "__main__":
    main()
