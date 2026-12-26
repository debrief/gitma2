"""Spec 055: can spec 054's AIS-trained model (four refining passes) be exported for the page?

    PYTHONPATH=src:scripts/research python scripts/research/fan_model_export.py <checkpoint> \\
        <config.json> <out.onnx>

A feasibility check, not a deliverable: the model is not in the page. Two operators of the
refining geometry do not export as written (``asinh`` has no ONNX symbol at opset 17, and the
exporter's ``atan2`` returns NaN at the origin, which masked rows reach), so both are swapped for
exportable forms while tracing; ``refine.py`` itself is not changed. The traced graph is fixed
at the batch size it was traced with (the geometry's row gather), here 1. Prints the largest
difference between onnxruntime and PyTorch (last pass: mean, log variance, manoeuvre logit) on
four used real periods.
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import split_fresh as sf
import torch

from tma2.regress.model import RegressorConfig
from tma2.regress.period_data import inputs_of
from tma2.regress.predict import load_model


class LastPass(torch.nn.Module):
    def __init__(self, model: torch.nn.Module) -> None:
        super().__init__()
        self.model = model

    def forward(self, f: torch.Tensor, mask: torch.Tensor) -> tuple[torch.Tensor, ...]:
        return tuple(self.model.forward_passes(f, mask)[-1])


def main(ckpt: str, config: str, out: str) -> None:
    import onnxruntime as ort

    raw = json.loads(Path(config).read_text())
    known = {f.name for f in dataclasses.fields(RegressorConfig)}
    cfg = RegressorConfig(**{k: v for k, v in raw.get("config", raw).items() if k in known})
    model = load_model(cfg, Path(ckpt))
    f = torch.zeros(1, cfg.max_rows, cfg.n_features)
    mask = torch.ones(1, cfg.max_rows, dtype=torch.bool)
    asinh, atan2 = torch.asinh, torch.atan2
    torch.asinh = lambda x: torch.sign(x) * torch.log(x.abs() + torch.sqrt(x * x + 1))
    torch.atan2 = lambda y, x: atan2(y, torch.where((x == 0) & (y == 0), torch.ones_like(x), x))
    try:
        torch.onnx.export(LastPass(model).eval(), (f, mask), out, input_names=["features", "mask"],
                          output_names=["mean", "logvar", "logit"], opset_version=17, dynamo=False)  # fmt: skip
    finally:
        torch.asinh, torch.atan2 = asinh, atan2
    ses = ort.InferenceSession(out)
    sp = json.loads(Path("configs/split/fresh-413.json").read_text())["splits"]["real"]
    worst = np.zeros(3)
    for p, _ in sf.real_periods(sp["real"], sp["ranges"], 0, 4, False):
        q = SimpleNamespace(
            ordinal=p.ordinal, first=0, rows=len(p.t), dt=5.0,
            own=np.column_stack([p.t, p.own[:, 0], p.own[:, 1]]),
            obs=np.column_stack([p.t, p.z, p.valid.astype(float)]),
            meta={"parameters": {"noise_sigma_rad": p.sigma}},
        )  # fmt: skip
        ff, mm, _ = inputs_of([q], cfg.max_rows)  # type: ignore[list-item]
        with torch.no_grad():
            ref = model.forward_passes(torch.from_numpy(ff), torch.from_numpy(mm))[-1]
        got = ses.run(None, {"features": ff, "mask": mm})
        worst = np.maximum(
            worst, [float(np.abs(a.numpy() - b).max()) for a, b in zip(ref, got, strict=True)]
        )
    print(json.dumps({"bytes": Path(out).stat().st_size, "largest_difference": worst.tolist()}))


if __name__ == "__main__":
    main(*sys.argv[1:])
