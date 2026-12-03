"""Spec 050: the refining model's geometry features and its passes."""

from __future__ import annotations

import json

import numpy as np
import torch

from tma2.regress import period_data as pdata
from tma2.regress import refine
from tma2.regress.model import Regressor, RegressorConfig
from tma2.regress.train import config_digest, period_loss

MIX = "configs/regress/rf-mix-stage1.json"


def _cfg(**kw: object) -> RegressorConfig:
    base: dict[str, object] = dict(
        id="t",
        layers=1,
        width=32,
        heads=2,
        feedforward=64,
        patch_rows=6,
        max_rows=1440,
        causal=False,
        manoeuvre_head=True,
        n_features=9,
        data="periods",
        mix=MIX,
        stream_seed=339,
        val_seed=339,
        batch_scenarios=24,
    )
    base.update(kw)
    return RegressorConfig(**base)  # type: ignore[arg-type]


def _batch(cfg: RegressorConfig) -> pdata.PeriodTensors:
    return pdata.batch_at(cfg, pdata.load_mix(cfg.mix), 0)


def test_old_configurations_keep_their_digest() -> None:
    """The new fields are omitted at their defaults: spec 016's plans digest as they did."""
    raw = json.load(open("configs/regress/tlm-s1.json"))["config"]
    cfg = RegressorConfig(**raw)
    assert not {"passes", "refine_layers", "geometry", "pass_decay"} & set(cfg.to_json())
    assert config_digest(_cfg(passes=3, refine_layers=1)) != config_digest(_cfg())


def test_residuals_at_the_truth_are_noise_on_a_held_course() -> None:
    cfg = _cfg(batch_scenarios=96)
    x = _batch(cfg)
    y, _label, w, _last = pdata.token_targets(x, cfg.patch_rows)
    g = refine.prepare(torch.from_numpy(x.f), torch.from_numpy(x.mask), cfg.patch_rows)
    quiet = torch.from_numpy((x.family == 2)[:, None] & (w > 0))
    assert int(quiet.sum()) > 1000
    truth = refine.features(g, torch.from_numpy(y))
    wrong = y.copy()
    wrong[..., 1] += 0.1  # 1 m/s
    off = refine.features(g, torch.from_numpy(wrong))
    assert torch.isfinite(truth).all() and torch.isfinite(off).all()
    for i, k in enumerate(refine.LAGS):
        c = 3 + refine.PER_LAG * i
        there = quiet & (truth[..., c + 3] > 0)
        res = truth[..., c][there]
        # zero mean, about the sd of a mean of six bearing errors plus the anchor's
        assert abs(float(res.mean())) < 0.05, k
        assert 0.3 < float(res.std()) < 0.7, k
        assert float(truth[..., c + 2][there].abs().median()) < 0.01, k
        if abs(k) >= 16:  # a velocity error shows at long lags
            assert float(off[..., c][there].abs().median()) > 2 * float(res.abs().median()), k
    # tokens that do not exist state nothing
    assert float(truth[torch.from_numpy(w == 0)].abs().max()) == 0.0


def test_passes_start_equal_and_every_pass_is_trained() -> None:
    cfg = _cfg(passes=3, refine_layers=1)
    torch.manual_seed(0)
    model = Regressor(cfg)
    x = _batch(cfg)
    f, mask = torch.from_numpy(x.f), torch.from_numpy(x.mask)
    out = model.forward_passes(f, mask)
    assert len(out) == 3
    last = model.forward_all(f, 0, mask)
    assert all(torch.equal(a, b) for a, b in zip(out[-1], last, strict=True))
    nn = torch.nn
    nn.init.normal_(model.head.weight, std=0.02)
    nn.init.normal_(model.refine_head.weight, std=0.02)
    loss, parts = period_loss(model, x, torch.device("cpu"), False)
    loss.backward()  # type: ignore[no-untyped-call]
    assert "first_mean" in parts
    for name, p in model.named_parameters():
        assert p.grad is not None and bool(torch.isfinite(p.grad).all()), name
    assert float(model.refine_in.weight.grad.abs().sum()) > 0  # type: ignore[union-attr]


def test_the_twin_without_geometry_sees_only_the_estimate() -> None:
    cfg = _cfg(passes=2, refine_layers=1, geometry=False)
    x = _batch(cfg)
    y, _label, _w, _last = pdata.token_targets(x, cfg.patch_rows)
    g = refine.refine_inputs(None, torch.from_numpy(y), torch.zeros_like(torch.from_numpy(y)))
    assert g.shape[-1] == refine.N_REFINE
    assert float(g[..., : refine.N_GEOMETRY].abs().max()) == 0.0
    assert np.isfinite(g.numpy()).all()
