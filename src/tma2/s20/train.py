"""Train the range-function judge (note 20, design A) on a bank (``tma2.s20.bank``).

    python -m tma2.s20.train --bank bank.npz --config '{"updates": 2000}' --out <dir> \
        [--device cuda]

Validation: a held-out tenth of the bank (by index hash), the share of classes whose truth is
ranked first among K and the mean rank, read every ``every`` updates; the last weights and a
record are written to ``out`` (``judge.pt``, ``record.json``). ``--limit-seconds`` stops early.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch

from .judge import Judge, JudgeConfig, batch_from, class_loss, deformations


def split_index(n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    is_val = rng.random(n) < 0.1
    return np.flatnonzero(~is_val), np.flatnonzero(is_val)


@torch.no_grad()
def evaluate(
    model: Judge, bank: dict[str, Any], idx: np.ndarray, cfg: JudgeConfig, device: str
) -> dict[str, Any]:
    model.eval()
    gen = torch.Generator(device=device).manual_seed(cfg.seed + 7)
    first: list[bool] = []
    ranks: list[int] = []
    losses: list[float] = []
    by_src: dict[str, list[bool]] = {}
    for s in range(0, len(idx), cfg.batch):
        part = idx[s : s + cfg.batch]
        own, tgt, mask = batch_from(bank, part, device)
        g = deformations(len(part), cfg.k, own.shape[1], gen, cfg.small_share, device)
        from .judge import candidates, features

        e = model(features(own, candidates(own, tgt, g), mask), mask[:, 1:])
        r = (e[:, 1:] >= e[:, :1]).sum(1)
        zero = torch.zeros(len(part), dtype=torch.long, device=device)
        ce = torch.nn.functional.cross_entropy(e, zero, reduction="sum")
        losses.append(float(ce))
        first += (r == 0).tolist()
        ranks += r.tolist()
        for src, ok in zip(bank["source"][part].tolist(), (r == 0).tolist(), strict=True):
            by_src.setdefault(str(src), []).append(ok)
    model.train()
    return {
        "first": float(np.mean(first)),
        "mean_rank": float(np.mean(ranks)),
        "loss": sum(losses) / len(idx),
        "first_by_source": {k: float(np.mean(v)) for k, v in by_src.items()},
    }


def train(
    bank_path: str, cfg: JudgeConfig, out: Path, device: str, limit_s: float
) -> dict[str, Any]:
    t0 = time.time()
    z = np.load(bank_path)
    bank = {k: z[k] for k in z.files}
    tr, va = split_index(len(bank["points"]), cfg.seed)
    torch.manual_seed(cfg.seed)
    model = Judge(cfg).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, cfg.lr, total_steps=cfg.updates, pct_start=0.05
    )
    gen = torch.Generator(device=device).manual_seed(cfg.seed)
    rng = np.random.default_rng(cfg.seed)
    log = []
    every = max(cfg.updates // 20, 50)
    stopped = "updates"
    for u in range(cfg.updates):
        idx = rng.choice(tr, cfg.batch)
        own, tgt, mask = batch_from(bank, idx, device)
        # augmentation: reflect east-west at random (rotation is removed by the features)
        flip = torch.from_numpy(rng.random(cfg.batch) < 0.5).to(device)
        sgn = torch.where(flip, -1.0, 1.0)[:, None]
        own = torch.stack([own[..., 0] * sgn, own[..., 1]], -1)
        tgt = torch.stack([tgt[..., 0] * sgn, tgt[..., 1]], -1)
        g = deformations(cfg.batch, cfg.k, own.shape[1], gen, cfg.small_share, device)
        loss = class_loss(model, own, tgt, mask, g)
        opt.zero_grad()
        loss.backward()  # type: ignore[no-untyped-call]
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        if (u + 1) % every == 0 or u + 1 == cfg.updates:
            ev = evaluate(model, bank, va[:4096], cfg, device)
            log.append(
                {"update": u + 1, "train_loss": float(loss), **ev, "seconds": time.time() - t0}
            )
            print(json.dumps(log[-1]), flush=True)
        if time.time() - t0 > limit_s:
            stopped = "time"
            break
    out.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), out / "judge.pt")
    rec = {"config": cfg.to_json(), "bank": bank_path, "periods": int(len(bank["points"])),
           "source_names": bank["source_names"].tolist(), "log": log, "stopped": stopped,
           "updates": u + 1, "seconds": time.time() - t0, "device": device}  # fmt: skip
    (out / "record.json").write_text(json.dumps(rec, indent=1) + "\n")
    return rec


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="tma2.s20.train", description=__doc__)
    ap.add_argument("--bank", required=True)
    ap.add_argument("--config", default="{}")
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--limit-seconds", type=float, default=1e9)
    a = ap.parse_args(argv)
    cfg = JudgeConfig(**json.loads(a.config))
    train(a.bank, cfg, Path(a.out), a.device, a.limit_seconds)


if __name__ == "__main__":
    main()
