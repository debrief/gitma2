"""Spec 042: declared against true manoeuvres, matched one to one, from stored paths (FR-015).

    uv run python scripts/research/gc_match.py --man <dir>... --out <record> --setting '<Follow JSON>'

For cut-ctl, cut-hard and the given setting, at each engagement's last scored row: the true
changes begun by that row are matched one to one with the declared spans (spec 041's rule:
overlap within 120 s, nearest midpoint first, each span used once). Reported per condition: the
share of changes missed, declared spans matched to no change per engagement, and the chance
rate: the share "found" when each engagement's changes are laid over the next engagement's
declarations at that engagement's own last row.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import gc_eval as ge
import numpy as np
from hc_match import match

from tma2.headroom.follow import Follow, declare

ROOT = Path(__file__).resolve().parents[2]
BOOT = 2000


def last(e: dict[str, Any], s: Follow) -> tuple[int, list[tuple[int, int]]] | None:
    row = e["variants"]["full"][-1]
    if row["path"] is None:
        return None
    return int(row["k"]), [(int(a), int(b)) for a, b in row["path"][declare(row, s)]["spans"]]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--man", nargs="+", required=True)
    ap.add_argument("--man-pack", nargs="*")
    ap.add_argument("--out", required=True)
    ap.add_argument("--setting", required=True)
    a = ap.parse_args()
    proto = json.loads((ROOT / "configs/gc/protocol.json").read_text())
    systems = {"cut-ctl": Follow(**proto["controls"]["cut-ctl"]),
               "cut-hard": Follow(**proto["controls"]["cut-hard"]),
               "cut-gate": Follow.of(json.loads(a.setting))}  # fmt: skip
    man = ge.load(a.man, a.man_pack)
    rng = np.random.default_rng(42)
    out: dict[str, Any] = {}
    lines = ["# Declared against true manoeuvres, one to one (at each engagement's last scored row)",
             "", "| condition | system | true changes | missed | declared, matched to none, an engagement | chance of \"finding\" a change |",
             "|---|---|---|---|---|---|"]  # fmt: skip
    for c in [x for x in proto["conditions"] if x in man]:
        for name, s in systems.items():
            got = [(e, last(e, s)) for e in man[c]]
            got = [(e, g) for e, g in got if g is not None]
            miss, extra, chance, n = [], [], [], 0
            for i, (e, (k, spans)) in enumerate(got):
                ms = [m for m in e["manoeuvres"] if m["start_index"] <= k]
                found, left = match(ms, spans)
                other = got[(i + 1) % len(got)][1][1]
                cf, _ = match(ms, [sp for sp in other if sp[0] <= k])
                n += len(ms)
                miss.append([len(ms), len(ms) - sum(found)])
                extra.append(left)
                chance.append([len(ms), sum(cf)])
            m, ch = np.asarray(miss, float), np.asarray(chance, float)
            idx = rng.integers(0, len(m), (BOOT, len(m)))
            bt = m[idx, 1].sum(1) / np.maximum(m[idx, 0].sum(1), 1.0)
            r = {"changes": n, "missed": float(m[:, 1].sum() / max(m[:, 0].sum(), 1.0)),
                 "missed_ci": [float(np.quantile(bt, 0.025)), float(np.quantile(bt, 0.975))],
                 "unmatched_per_engagement": float(np.mean(extra)),
                 "chance": float(ch[:, 1].sum() / max(ch[:, 0].sum(), 1.0))}  # fmt: skip
            out.setdefault(c, {})[name] = r
            lines.append(f"| {ge.NAMES.get(c, c)} | {name} | {n} | {r['missed']:.3f} "
                         f"[{r['missed_ci'][0]:.3f}, {r['missed_ci'][1]:.3f}] | "
                         f"{r['unmatched_per_engagement']:.2f} | {r['chance']:.2f} |")  # fmt: skip
    dest = Path(a.out)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "match.json").write_text(json.dumps(out, indent=1) + "\n")
    (dest / "match.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
