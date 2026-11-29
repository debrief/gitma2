"""Spec 041: false declarations on held-course targets, any scored system, paired.

    uv run python scripts/research/hc_held.py <dir with <condition>/{segmentations,predictions}> \
        <out dir> <dir of scannull-*.json> --systems c2,c2-edit,cut-ctl,cut-hard [--pair cut-hard,cut-ctl]

As spec 040's sl_e2held.py (engagements whose target changes are left out by ordinal from
tma2-scannull's records of the same split), for any named systems: segmenters from their dumped
segmentations, the others from the manoeuvre spans in their prediction rows. ``--pair a,b``
adds the paired difference a − b in the share of engagements with a false declaration, with an
engagement-bootstrap interval.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from sl_e1 import _declared, _segments  # noqa: E402

BOOT = 2000


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs")
    ap.add_argument("out")
    ap.add_argument("scan")
    ap.add_argument("--systems", required=True)
    ap.add_argument("--pair", action="append", default=[])
    a = ap.parse_args()
    changed = {e["ordinal"] for p in Path(a.scan).glob("scannull-off-*.json")
               for e in json.loads(p.read_text())["engagements"] if e["target_changes"]}  # fmt: skip
    rng = np.random.default_rng(41)
    summary: dict[str, Any] = {}
    lines = ["# False declarations on held-course targets", ""]
    for cdir in sorted(p for p in Path(a.runs).iterdir() if (p / "predictions").exists()):
        flags: dict[str, dict[int, bool]] = {}
        per_row: dict[str, float] = {}
        for s in a.systems.split(","):
            seg = cdir / "segmentations" / f"{s}.ndjson.gz"
            tab = _segments(seg) if seg.exists() else _declared(cdir / "predictions", s)
            by: dict[int, list[int]] = {}
            for (o, _k), spans in tab.items():
                if o not in changed:
                    by.setdefault(o, []).append(len(spans))
            flags[s] = {o: max(v) > 0 for o, v in by.items()}
            per_row[s] = float(np.mean([x for v in by.values() for x in v])) if by else float("nan")
        lines += [f"## {cdir.name}", "", "| system | engagements | any false declaration | declared a row |",
                  "|---|---|---|---|"]  # fmt: skip
        summary[cdir.name] = {"systems": {}, "pairs": {}}
        for s, f in flags.items():
            x = np.array([f[o] for o in sorted(f)], float)
            if not x.size:
                continue
            b = x[rng.integers(0, x.size, (BOOT, x.size))].mean(1)
            ci = [float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))]
            summary[cdir.name]["systems"][s] = {"n": int(x.size), "rate": float(x.mean()), "ci": ci,
                                                "per_row": per_row[s]}  # fmt: skip
            lines.append(
                f"| {s} | {x.size} | {x.mean():.3f} [{ci[0]:.3f}, {ci[1]:.3f}] | {per_row[s]:.2f} |"
            )
        for pr in a.pair:
            p, q = pr.split(",")
            common = sorted(set(flags.get(p, {})) & set(flags.get(q, {})))
            if not common:
                continue
            d = np.array([float(flags[p][o]) - float(flags[q][o]) for o in common])
            b = d[rng.integers(0, d.size, (BOOT, d.size))].mean(1)
            ci = [float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))]
            summary[cdir.name]["pairs"][pr] = {
                "n": int(d.size),
                "difference": float(d.mean()),
                "ci": ci,
            }
            lines.append(
                f"| {p} − {q} (paired) | {d.size} | {d.mean():+.3f} [{ci[0]:+.3f}, {ci[1]:+.3f}] | |"
            )
        lines.append("")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "held.json").write_text(json.dumps(summary, indent=1) + "\n")
    (out / "held.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
