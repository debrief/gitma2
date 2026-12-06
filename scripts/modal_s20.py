# mypy: ignore-errors
"""Note 20, design A: train the range-function judge on a Modal GPU.

    modal run scripts/modal_s20.py --plan configs/s20/<plan>.json --bank <name on the volume>
        --out <dir> --run-name <name> --commit <sha>

The bank (``tma2.s20.bank``) is built on Actions and put on the volume ``gitma2-regress`` under
``s20/`` before this runs. One call trains once, up to the plan's ``segment_limit_seconds``; the
record (with ``gpu_seconds`` and ``segments[0].started``, so ``tma2.regress.ledger`` counts it)
and the weights come back to the caller. Functions at module scope (AGENTS.md, Modal).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import modal

STARTUP_SECONDS = 600
MAX_SECONDS = 5 * 3600

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("torch==2.15.0", "numpy")
    .add_local_python_source("tma2")
)
app = modal.App("gitma2-s20", image=image)
volume = modal.Volume.from_name("gitma2-regress", create_if_missing=True)


def _train(plan_json: str, bank: str, run_name: str, commit: str) -> tuple[str, bytes, str]:
    import torch

    from tma2.s20.judge import JudgeConfig
    from tma2.s20.train import train

    t0 = time.time()
    plan = json.loads(plan_json)
    limit = int(plan["segment_limit_seconds"])
    if limit > MAX_SECONDS:
        raise ValueError("segment_limit_seconds is above the function's limit")
    if not torch.cuda.is_available():
        raise RuntimeError("no GPU in the container")
    out = Path("/vol/s20/runs") / run_name
    rec = train(f"/vol/s20/{bank}", JudgeConfig(**plan["config"]), out, "cuda", limit)
    volume.commit()
    rec.update({"gpu_seconds": time.time() - t0, "segments": [{"started": t0}],
                "plan": plan, "commit": commit, "run_name": run_name})  # fmt: skip
    return json.dumps(rec), (out / "judge.pt").read_bytes(), (out / "record.json").read_text()


_OPTS = {"timeout": MAX_SECONDS + STARTUP_SECONDS, "volumes": {"/vol": volume}}


@app.function(gpu="T4", cpu=4.0, **_OPTS)
def train_t4c4(plan_json: str, bank: str, run_name: str, commit: str) -> tuple[str, bytes, str]:
    return _train(plan_json, bank, run_name, commit)


@app.function(gpu="L4", **_OPTS)
def train_l4(plan_json: str, bank: str, run_name: str, commit: str) -> tuple[str, bytes, str]:
    return _train(plan_json, bank, run_name, commit)


FUNCS = {"T4-4C": train_t4c4, "L4": train_l4}


@app.local_entrypoint()
def main(plan: str, bank: str, out: str, run_name: str, commit: str = "unknown") -> None:
    text = Path(plan).read_text()
    gpu = json.loads(text).get("gpu", "T4-4C")
    if gpu not in FUNCS:
        raise SystemExit(f"plan gpu {gpu!r}: one of {', '.join(FUNCS)}")
    rec, weights, train_rec = FUNCS[gpu].remote(text, bank, run_name, commit)
    dest = Path(out)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "run.json").write_text(json.dumps(json.loads(rec), indent=1, sort_keys=True) + "\n")
    (dest / "judge.pt").write_bytes(weights)
    (dest / "record.json").write_text(train_rec)
    r = json.loads(rec)
    print(f"{r['stopped']}: {r['updates']} updates, {r['gpu_seconds']:.0f} GPU seconds")
