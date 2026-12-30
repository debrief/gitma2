"""Spec 055: golden statements of the AIS model retrained with lost bearings, for the page's port
(aismodel_node.mjs). The inputs are the golden periods of the leg splitter
(``demo/golden-evidence.json``, spent seed 341), lost bearings given as lost.

    PYTHONPATH=src:scripts/research python conformance/onnx/aismodel_golden.py <checkpoint> \\
        <config.json> <out.json>

The checkpoint is ``605cb175…`` of ``results/cputrain-ais-loss-full-ci-51520667298``. Stored at
every sixth row: range (m), the sds of ln range and of the two velocity components, the velocity
means (model frame, units of 10 m/s) and the 5, 25, 50, 75 and 95% points of range.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import fan_model as fm
import numpy as np

from tma2.regress.frame import L_UNIT
from tma2.regress.model import RegressorConfig
from tma2.regress.predict import load_model

STEP = 6


def main(ckpt: str, config: str, out: str) -> None:
    raw = json.loads(Path(config).read_text())
    known = {f.name for f in dataclasses.fields(RegressorConfig)}
    cfg = RegressorConfig(**{k: v for k, v in raw.get("config", raw).items() if k in known})
    model = load_model(cfg, Path(ckpt))
    here = Path(__file__).parent / "demo" / "golden-evidence.json"
    cases = []
    for i, c in enumerate(json.loads(here.read_text())["cases"]):
        z = np.asarray(c["z"])
        p = SimpleNamespace(
            ordinal=i, t=np.arange(z.shape[0]) * float(c["dt"]),
            own=np.column_stack([c["ox"], c["oy"]]), z=z,
            valid=np.array([v == "1" for v in c["valid"]]), sigma=float(c["sigma"]),
        )  # fmt: skip
        _trk, ln, s, vm, n = fm.stated(model, p)
        r = L_UNIT * np.exp(ln)
        k = slice(0, n, STEP)
        cases.append({
            "id": c["id"], "step": STEP, "range": r[k].tolist(), "sd": s[k].tolist(),
            "velocity": vm[k].tolist(),
            "range_points": (r[k, None] * np.exp(fm.Z[None, :] * s[k, :1])).tolist(),
        })  # fmt: skip
    Path(out).write_text(json.dumps({
        "what": "the retrained AIS model's statements on the leg splitter's golden periods",
        "checkpoint_sha256": hashlib.sha256(Path(ckpt).read_bytes()).hexdigest(),
        "cases": cases,
    }))  # fmt: skip


if __name__ == "__main__":
    main(*sys.argv[1:])
