"""Spec 040 E2 (FR-022): false declarations on held-course targets by the scored systems.

    uv run python scripts/research/sl_e2held.py <dir with <condition>/{segmentations,predictions}> <out> <dir of scannull-*.json>

Engagements whose target makes a change are left out by ordinal, from tma2-scannull's records
of the same split (truth, used only to select). Reported: the share of engagements, and of scored rows, at which each system
has declared at least one target transition. C″ and C with edited bearings from their dumped
segmentations, the cut control from the manoeuvre spans in its rows. Engagement-bootstrap
intervals.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from sl_e1 import _declared, _segments  # noqa: E402

BOOT = 2000


def main() -> int:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    changed = {
        e["ordinal"]
        for p in Path(sys.argv[3]).glob("scannull-off-*.json")
        for e in json.loads(p.read_text())["engagements"]
        if e["target_changes"]
    }
    rng = np.random.default_rng(40)
    lines = ["# E2: false declarations on held-course targets", ""]
    summary: dict[str, object] = {}
    for cdir in sorted(p for p in src.iterdir() if (p / "predictions").exists()):
        systems = {}
        for s in ("c2", "c2-edit"):
            p = cdir / "segmentations" / f"{s}.ndjson.gz"
            if p.exists():
                systems[s] = _segments(p)
        systems["cut-ctl"] = _declared(cdir / "predictions", "cut-ctl")
        lines += [f"## {cdir.name}", "",
                  "| system | engagements | any false declaration | rows | rows with one | declared per row |",
                  "|---|---|---|---|---|---|"]  # fmt: skip
        summary[cdir.name] = {}
        for s, tab in systems.items():
            by: dict[int, list[int]] = {}
            for (o, _k), spans in tab.items():
                by.setdefault(o, []).append(len(spans))
            eng = sorted(o for o in by if o not in changed)
            anyf = np.array([max(by[o]) > 0 for o in eng], dtype=float)
            idx = rng.integers(0, len(eng), (BOOT, len(eng)))
            ci = np.quantile(anyf[idx].mean(1), [0.025, 0.975])
            rows = np.concatenate([by[o] for o in eng])
            res = {"engagements": len(eng), "any": float(anyf.mean()), "any_ci": ci.tolist(),
                   "rows": int(rows.size), "rows_with": float((rows > 0).mean()),
                   "per_row": float(rows.mean())}  # fmt: skip
            summary[cdir.name][s] = res  # type: ignore[index]
            lines.append(f"| {s} | {len(eng)} | {res['any']:.3f} [{ci[0]:.3f}, {ci[1]:.3f}] | "
                         f"{rows.size} | {res['rows_with']:.3f} | {res['per_row']:.2f} |")  # fmt: skip
        lines.append("")
    out.mkdir(parents=True, exist_ok=True)
    (out / "held-tables.md").write_text("\n".join(lines) + "\n")
    (out / "held-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
