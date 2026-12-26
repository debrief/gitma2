"""Training loop for the regressor (spec 012 research R3): on-the-fly data, a time limit,
checkpoints and resume. One process trains one segment; ``run.json`` accumulates segments.

With ``data: "periods"`` (spec 016 research R7, R9) the stream is ``period_data``'s, the loss is
the state's β-NLL plus ``manoeuvre_weight`` × the manoeuvre logit's cross-entropy over tokens
that exist, and the monitor is a slice of the same stream seed far from the training indices."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch

from tma2.data.provenance import read_git_provenance

from . import period_data as pdata
from .data import Tensors, batch_at, load_ranges, supervised, validation
from .mixture import load_mix
from .model import Regressor, RegressorConfig, beta_nll, manoeuvre_bce


def config_digest(cfg: RegressorConfig) -> str:
    return hashlib.sha256(json.dumps(cfg.to_json(), sort_keys=True).encode()).hexdigest()


def lr_at(cfg: RegressorConfig, update: int) -> float:
    if update < cfg.warmup_updates:
        return cfg.learning_rate * (update + 1) / cfg.warmup_updates
    p = (update - cfg.warmup_updates) / max(1, cfg.total_updates - cfg.warmup_updates)
    return cfg.learning_rate * 0.5 * (1.0 + math.cos(math.pi * min(1.0, p)))


def _loss(
    model: Regressor, x: Tensors, offset: int, device: torch.device, amp: bool
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    patch = model.patch
    f = torch.from_numpy(x.f).to(device)
    last = offset + (np.arange(x.f.shape[1] // patch) + 1) * patch - 1
    keep = np.minimum(last, x.f.shape[1] - 1)
    y = torch.from_numpy(x.y[:, keep]).to(device)
    w = torch.from_numpy(supervised(x.mask, patch, offset)).to(device)
    with torch.autocast(device.type, enabled=amp):
        mean, logvar = model(f, offset)
    mean, logvar = mean.float(), logvar.float()
    return beta_nll(mean, logvar, y, w, model.cfg.beta), mean, y, w


def evaluate(model: Regressor, val: Tensors, device: torch.device, amp: bool) -> dict[str, float]:
    """Loss, and the median absolute error of ln range and of velocity (m/s) on supervised
    tokens at least 10 min after the ownship zig."""
    model.eval()
    losses, e_r, e_v = [], [], []
    patch = model.patch
    with torch.no_grad():
        for s in range(0, val.f.shape[0], 128):
            part = Tensors(*(a[s : s + 128] for a in (val.f, val.y, val.mask, val.zig, val.index)))
            loss, mean, y, w = _loss(model, part, 0, device, amp)
            losses.append(float(loss) * part.f.shape[0])
            last = (np.arange(part.f.shape[1] // patch) + 1) * patch - 1
            late = torch.from_numpy((last[None, :] >= part.zig[:, None] + 60).astype(np.float32))
            sel = (w.cpu() * late) > 0
            d = (mean - y).cpu()
            e_r.append(d[..., 0][sel].abs())
            e_v.append((d[..., 1:][sel].pow(2).sum(-1).sqrt()) * 10.0)
    model.train()
    return {
        "loss": sum(losses) / val.f.shape[0],
        "ln_range_abs_median": float(torch.cat(e_r).median()) if e_r else math.nan,
        "velocity_mps_median": float(torch.cat(e_v).median()) if e_v else math.nan,
    }


def period_loss(
    model: Regressor, x: pdata.PeriodTensors, device: torch.device, amp: bool
) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
    """(loss, parts) on a batch of periods. Tokens start at the period's first row (no folding
    offset: the model reads the whole period); parts: the two loss terms, the predicted mean,
    the target and the tokens that exist."""
    cfg = model.cfg
    y_np, label_np, w_np, _last = pdata.token_targets(x, model.patch)
    f = torch.from_numpy(x.f).to(device)
    mask = torch.from_numpy(x.mask).to(device)
    y, w = torch.from_numpy(y_np).to(device), torch.from_numpy(w_np).to(device)
    if cfg.passes > 1:  # spec 050: every pass is trained, later passes weighted more
        label = torch.from_numpy(label_np).to(device)
        with torch.autocast(device.type, enabled=amp):
            passes = model.forward_passes(f, mask)
        total = torch.zeros((), device=device)
        norm = 0.0
        parts = {}
        for k, (mean, logvar, logit) in enumerate(passes):
            wk = cfg.pass_decay ** (len(passes) - 1 - k)
            state = beta_nll(mean, logvar, y, w, cfg.beta, cfg.velocity_weight)
            man = manoeuvre_bce(logit, label, w)
            total = total + wk * (state + cfg.manoeuvre_weight * man)
            norm += wk
            parts = {"state": state, "manoeuvre": man, "mean": mean, "y": y, "w": w}
        parts["first_mean"] = passes[0][0]
        return total / norm, parts
    with torch.autocast(device.type, enabled=amp):
        if cfg.manoeuvre_head:
            mean, logvar, logit = model.forward_all(f, 0, mask)
        else:
            mean, logvar = model(f, 0, mask)
    mean, logvar = mean.float(), logvar.float()
    state = beta_nll(mean, logvar, y, w, cfg.beta, cfg.velocity_weight)
    parts = {"state": state, "mean": mean, "y": y, "w": w}
    if not cfg.manoeuvre_head:
        return state, parts
    parts["manoeuvre"] = manoeuvre_bce(logit.float(), torch.from_numpy(label_np).to(device), w)
    return state + cfg.manoeuvre_weight * parts["manoeuvre"], parts


def _accumulate(
    model: Regressor,
    x: pdata.PeriodTensors,
    parts: int,
    opt: torch.optim.Optimizer,
    scaler: Any,
    device: torch.device,
    amp: bool,
) -> torch.Tensor:
    """The gradient of ``period_loss`` on the batch, accumulated over ``parts`` slices of it
    (each weighted by its share of the batch's existing tokens, the loss's own normalisation).
    Returns the batch's loss, detached; the caller clips and steps."""
    n = x.mask.shape[0]
    tokens = x.mask[:, :: model.patch].sum(axis=1).astype(np.float64)
    opt.zero_grad(set_to_none=True)
    total = torch.zeros((), device=device)
    for rows in np.array_split(np.arange(n), parts):
        if rows.size == 0 or tokens[rows].sum() == 0:
            continue
        part = dataclasses.replace(
            x,
            **{
                f.name: getattr(x, f.name)[rows]
                for f in dataclasses.fields(x)
                if isinstance(getattr(x, f.name), np.ndarray) and getattr(x, f.name).shape[0] == n
            },
        )
        loss, _ = period_loss(model, part, device, amp)
        loss = loss * float(tokens[rows].sum() / tokens.sum())
        scaler.scale(loss).backward()
        total = total + loss.detach()
    return total


def evaluate_periods(
    model: Regressor, val: pdata.PeriodTensors, device: torch.device, amp: bool
) -> dict[str, float]:
    """Both loss terms and the median absolute error of ln range over the monitor's tokens."""
    model.eval()
    n = val.f.shape[0]
    tot = {"loss": 0.0, "state_loss": 0.0, "manoeuvre_loss": 0.0}
    e_r = []
    e_first: list[torch.Tensor] = []
    fam: list[torch.Tensor] = []
    with torch.no_grad():
        for s in range(0, n, 128):
            part = pdata.PeriodTensors(*(getattr(val, k)[s : s + 128] for k in pdata.FIELDS))
            loss, parts = period_loss(model, part, device, amp)
            k = part.f.shape[0]
            tot["loss"] += float(loss) * k
            tot["state_loss"] += float(parts["state"]) * k
            tot["manoeuvre_loss"] += float(parts.get("manoeuvre", torch.zeros(()))) * k
            sel = parts["w"] > 0
            e_r.append((parts["mean"] - parts["y"])[..., 0][sel].abs().cpu())
            fam.append(
                torch.from_numpy(part.family.astype(np.int64))[:, None].expand(sel.shape)[sel.cpu()]
            )
            if "first_mean" in parts:
                e_first.append((parts["first_mean"] - parts["y"])[..., 0][sel].abs().cpu())
    model.train()
    out = {k: v / n for k, v in tot.items()}
    out["ln_range_abs_median"] = float(torch.cat(e_r).median()) if e_r else math.nan
    if e_r:  # by family of the mix (spec 050 reads the held-course periods on their own)
        e, fm = torch.cat(e_r), torch.cat(fam)
        for i, name in enumerate(pdata.ALL_FAMILIES):
            if bool((fm == i).any()):
                out[f"ln_range_abs_median_{name}"] = float(e[fm == i].median())
    if e_first:
        out["ln_range_abs_median_first_pass"] = float(torch.cat(e_first).median())
    return out


class _Prefetch:
    """Batches of the period stream built ahead by worker processes, returned in update order
    (each is ``period_data.batch_at(cfg, mix, update)``, so the stream is what it is without
    them)."""

    def __init__(self, cfg: RegressorConfig, start: int, ahead: int) -> None:
        import multiprocessing as mp

        self.cfg, self.next, self.ahead = cfg, start, ahead
        ctx = mp.get_context("spawn")
        self.pool = ctx.Pool(cfg.prefetch_workers, initializer=_worker_init, initargs=(cfg,))
        self.queue: dict[int, Any] = {}
        self._fill()

    def _fill(self) -> None:
        while len(self.queue) < self.ahead and self.next < self.cfg.total_updates:
            self.queue[self.next] = self.pool.apply_async(_worker_batch, (self.next,))
            self.next += 1

    def get(self, update: int) -> pdata.PeriodTensors:
        r = self.queue.pop(update)
        self._fill()
        out: pdata.PeriodTensors = r.get()
        return out

    def close(self) -> None:
        self.pool.terminate()


_W: dict[str, Any] = {}


def _worker_init(cfg: RegressorConfig) -> None:
    torch.set_num_threads(1)
    _W["cfg"], _W["mix"] = cfg, pdata.load_mix(cfg.mix)


def _worker_batch(update: int) -> pdata.PeriodTensors:
    return pdata.batch_at(_W["cfg"], _W["mix"], update)


def train(
    cfg: RegressorConfig,
    out: Path,
    device_name: str = "cpu",
    resume: Path | None = None,
    limit_seconds: int | None = None,
    git_commit: str | None = None,
    init: Path | None = None,
) -> dict[str, Any]:
    gp = read_git_provenance()  # before any output
    commit = git_commit or gp.commit  # a remote container has no checkout: the caller's commit
    t0 = time.time()
    limit = cfg.limit_seconds if limit_seconds is None else limit_seconds
    device = torch.device(device_name)
    amp = cfg.precision == "amp" and device.type == "cuda"
    torch.manual_seed(cfg.seed)
    model = Regressor(cfg).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.learning_rate, weight_decay=cfg.weight_decay)
    scaler = torch.amp.GradScaler(device.type, enabled=amp)
    update = 0
    record: dict[str, Any] = {
        "config": cfg.to_json(),
        "config_sha256": config_digest(cfg),
        "segments": [],
        "validation": [],
    }
    if cfg.init_sha256 and resume is None:
        # spec 037: fine-tuning starts from a named checkpoint, checked by its digest
        from safetensors.torch import load_file

        if init is None:
            raise ValueError("this configuration starts from a checkpoint: pass init")
        if hashlib.sha256(init.read_bytes()).hexdigest() != cfg.init_sha256:
            raise ValueError("init: not the checkpoint the configuration names (init_sha256)")
        model.load_state_dict(load_file(str(init)))
        model.to(device)
    if resume is not None:
        st = torch.load(resume / "state.pt", map_location=device, weights_only=False)
        if st["config_sha256"] != record["config_sha256"]:
            raise ValueError("resume: the checkpoint was made with another configuration")
        model.load_state_dict(st["model"])
        opt.load_state_dict(st["opt"])
        scaler.load_state_dict(st["scaler"])
        update = int(st["update"])
        record = json.loads((resume / "run.json").read_text())
    periods = cfg.data == "periods"
    if periods:
        mix = pdata.load_mix(cfg.mix)
        monitor = pdata.monitor(cfg, mix)
    else:
        ranges = load_ranges(cfg.ranges)
        held = load_ranges(cfg.held_ranges) if cfg.held_fraction > 0 else None
        val = validation(cfg, ranges)
        emix = load_mix(cfg.error_mix) if cfg.error_mix else None
        val_mis = validation(cfg, ranges, emix) if emix is not None else None
    out.mkdir(parents=True, exist_ok=True)
    start_update = update
    seg: dict[str, Any] = {"start_update": update, "started": time.time(), "git_commit": commit}
    rng = np.random.default_rng(cfg.seed * 1_000_003 + update)

    def save(stopped: str) -> None:
        from safetensors.torch import save_file

        seg_now = {**seg, "end_update": update, "seconds": time.time() - t0}
        rec = {**record, "segments": [*record["segments"], seg_now]}
        seen = update * cfg.batch_scenarios
        secs = sum(s["seconds"] for s in rec["segments"])
        rec.update(
            updates=update,
            scenarios_seen=seen,
            train_seconds=secs,
            scenarios_per_second=(update - start_update)
            * cfg.batch_scenarios
            / max(time.time() - t0, 1e-9),
            device=device_name,
            gpu=torch.cuda.get_device_name(0) if device.type == "cuda" else None,
            torch=torch.__version__,
            cuda=torch.version.cuda,
            git_dirty=gp.dirty if git_commit is None else False,
            stopped=stopped,
        )
        sd = {k: v.detach().cpu().contiguous() for k, v in model.state_dict().items()}
        save_file(sd, str(out / "checkpoint.safetensors"))
        rec["checkpoint_sha256"] = hashlib.sha256(
            (out / "checkpoint.safetensors").read_bytes()
        ).hexdigest()
        torch.save(
            {
                "model": model.state_dict(),
                "opt": opt.state_dict(),
                "scaler": scaler.state_dict(),
                "update": update,
                "config_sha256": record["config_sha256"],
            },
            out / "state.pt",
        )
        (out / "run.json").write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")

    if cfg.init_sha256 and resume is None and not periods:
        # spec 037: where a fine-tune starts from, on the same monitors (the pilot lacked it)
        v0 = evaluate(model, val, device, amp)
        if val_mis is not None:
            v0.update({f"mis_{k}": x for k, x in evaluate(model, val_mis, device, amp).items()})
        v0.update(update=0, seconds=time.time() - t0)
        record["validation"].append(v0)
        print(json.dumps(v0), flush=True)
    last_save = time.time()
    stopped = "complete"
    pre = (
        _Prefetch(cfg, update, 3 * cfg.prefetch_workers)
        if periods and cfg.prefetch_workers > 0
        else None
    )
    model.train()
    while update < cfg.total_updates:
        if time.time() - t0 > limit:
            stopped = "limit"
            break
        for g in opt.param_groups:
            g["lr"] = lr_at(cfg, update)
        if periods:
            xb = pre.get(update) if pre is not None else pdata.batch_at(cfg, mix, update)
            if cfg.micro_batches > 1:
                loss = _accumulate(model, xb, cfg.micro_batches, opt, scaler, device, amp)
            else:
                loss, _ = period_loss(model, xb, device, amp)
        else:
            x = batch_at(cfg, ranges, update, held, emix)
            offset = int(rng.integers(0, cfg.patch_rows))
            loss, _, _, _ = _loss(model, x, offset, device, amp)
        if not (periods and cfg.micro_batches > 1):
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()  # type: ignore[no-untyped-call]
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt)
        scaler.update()
        update += 1
        if update % cfg.val_every_updates == 0 or update == cfg.total_updates:
            v = (
                evaluate_periods(model, monitor, device, amp)
                if periods
                else evaluate(model, val, device, amp)
            )
            if not periods and val_mis is not None:  # the same engagements under the mix
                vm = evaluate(model, val_mis, device, amp)
                v.update({f"mis_{k}": x for k, x in vm.items()})
            v.update(update=update, seconds=time.time() - t0, train_loss=float(loss.detach()))
            record["validation"].append(v)
            print(json.dumps(v), flush=True)
        if time.time() - last_save > cfg.checkpoint_seconds:
            save("running")
            last_save = time.time()
    if pre is not None:
        pre.close()
    save(stopped)
    result: dict[str, Any] = json.loads((out / "run.json").read_text())
    return result
