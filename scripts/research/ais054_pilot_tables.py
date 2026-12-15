"""Tables for spec 054's retraining pilots (experiments/20261212-ais054-ft-pilots/).

Reads the per-model, per-split read-outs written by ais054read.yml and prints ctl ÷ system
(geometric mean, period bootstrap) for the model's own track, the arc read-out and the gate.
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

MODELS = ["ais-ctl-s1", "ft-mse", "ft-msevel", "ft-simhalf"]
SPLITS = ["real-val", "wander-val", "man2"]
SYSTEMS = ["own", "arc-p0.3", "gate-p0.3"]
KEYS = ["control_over_model", "control_over_model_course", "control_over_model_speed"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("record", type=Path)
    a = ap.parse_args()
    out = ["# Retraining pilots on validation (ctl ÷ system)", ""]
    summary: dict[str, dict[str, dict[str, dict[str, float]]]] = {}
    for s in SPLITS:
        out += [
            f"## {s}",
            "",
            "| model | system | range | course | speed | periods |",
            "|---|---|---|---|---|---|",
        ]
        for m in MODELS:
            f = glob.glob(str(a.record / "readouts" / f"{m}-{s}" / "arc-*.json"))[0]
            d = json.load(open(f))[s]
            for sy in SYSTEMS:
                r = d[sy]
                cells = [f"{r[k]['ratio']:.3f} [{r[k]['lo']:.3f}, {r[k]['hi']:.3f}]" for k in KEYS]
                out.append(f"| {m} | {sy} | " + " | ".join(cells) + f" | {r[KEYS[0]]['periods']} |")
                summary.setdefault(s, {}).setdefault(m, {})[sy] = {
                    q: r[k]["ratio"]
                    for q, k in zip(["range", "course", "speed"], KEYS, strict=True)
                }
        out.append("")
    (a.record / "tables.md").write_text("\n".join(out))
    (a.record / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
