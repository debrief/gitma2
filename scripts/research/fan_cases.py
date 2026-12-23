"""Spec 055: periods for ``fan_bands.mjs`` from a seed's packs, as ``split_fresh.page`` writes them.

    PYTHONPATH=src:scripts/research python scripts/research/fan_cases.py <plan> <split> <start> \\
        <n> <work> <out.json>

Only for seeds already used: a fresh seed is generated in its registered run alone.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import split_dev as sd
import split_fresh as sf


def main(plan_file: str, split: str, start: str, n: str, work: str, out: str) -> None:
    plan = json.loads(Path(plan_file).read_text())
    sp, w = plan["splits"][split], Path(work)
    w.mkdir(parents=True, exist_ok=True)
    lost = bool(sp["bearing_loss"])
    if "real" in sp:
        ps = [p for p, _ in sf.real_periods(sp["real"], sp["ranges"], int(start), int(n), lost)]
    else:
        f = sf.pack(w, sp["ranges"], sp.get("condition"), plan["count"], plan["seed"])
        name = f.parent.name + ("L" if lost else "")
        ps = [p for p in sd.periods(str(w), name, int(start) + int(n)) if p.ordinal >= int(start)]
    Path(out).write_text(json.dumps({"cases": [
        {"id": f"{split}-{p.ordinal}", "lost": lost, "sigma": p.sigma, "ox": p.own[:, 0].tolist(),
         "oy": p.own[:, 1].tolist(), "z": np.where(p.valid, p.z, 0).tolist(),
         "valid": p.valid.astype(int).tolist(), "true": p.spans.tolist(), "tgt": p.tgt.tolist(),
         "noise": np.random.default_rng(p.ordinal).normal(0, p.sigma, len(p.t)).tolist()}
        for p in ps if len(p.t) <= 1440]}))  # fmt: skip


if __name__ == "__main__":
    main(*sys.argv[1:])
