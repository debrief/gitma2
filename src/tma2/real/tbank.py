"""Overnight AIS model (2026-12-08): a bank of real target tracks for the training stream.

One entry per 2-hour underway period of a split of the sprint pool (``real.split`` ordinals, in
order): the target's 5-s track (x, y, course, speed; float32, x and y from the period's first
point) and its derived manoeuvre spans (``real.segment.derive``, as ``real.engage`` labels them).
No ownship and no bearings: the training stream simulates those per engagement
(``real.tengage``), so one real track serves many geometries. Periods over ``MAX_DERIVED``
manoeuvres are left out, as spec 049's addendum 1.

    python -m tma2.real.tbank --split train --source sprint --out bank.npz [--days a,b]
    python -m tma2.real.tbank --merge part*.npz --out bank.npz
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

ROWS = 1441  # 2 h at 5 s
CLASSES = ("cargo", "tanker", "passenger", "fishing", "other")


def build(split: str, source: str, day_names: list[str] | None = None) -> dict[str, Any]:
    from tma2.real import segment, track
    from tma2.real.split import MAX_DERIVED, days

    tgts: list[np.ndarray] = []
    cls: list[int] = []
    spans: list[Any] = []
    keys: list[str] = []
    for f in days(split, source=source):
        if day_names and f.name[:10] not in day_names:
            continue
        for r in track.read_day(f):
            st = track.starts(r)
            if not st:
                continue
            ps, _ = track.periods(r, only=set(st))
            for p in ps:
                if p.tgt.shape[0] != ROWS:
                    continue
                d = segment.derive(p.tgt)
                if len(d) > MAX_DERIVED:
                    continue
                k = len(tgts)
                t = p.tgt[:, 1:5].astype(np.float64)
                t[:, 0:2] -= t[0, 0:2]
                tgts.append(t.astype(np.float32))
                cls.append(CLASSES.index(p.vclass) if p.vclass in CLASSES else len(CLASSES) - 1)
                spans += [[k, m["start_index"], m["end_index"]] for m in d]
                keys.append(f"{p.key}@{p.t0:.0f}")
    return {
        "tgt": np.stack(tgts) if tgts else np.zeros((0, ROWS, 4), np.float32),
        "vclass": np.array(cls, np.int8),
        "spans": np.array(spans, np.int32).reshape(-1, 3),
        "keys": np.array(keys),
    }


def merge(parts: list[dict[str, Any]]) -> dict[str, Any]:
    tg, vc, sp, ks, off = [], [], [], [], 0
    for p in parts:
        tg.append(p["tgt"])
        vc.append(p["vclass"])
        s = p["spans"].copy()
        s[:, 0] += off
        sp.append(s)
        ks.append(p["keys"])
        off += p["tgt"].shape[0]
    return {
        "tgt": np.concatenate(tg),
        "vclass": np.concatenate(vc),
        "spans": np.concatenate(sp),
        "keys": np.concatenate(ks),
    }


def digest(b: dict[str, Any]) -> str:
    """SHA-256 over the arrays (an .npz carries zip timestamps)."""
    h = hashlib.sha256()
    for k in ("tgt", "vclass", "spans"):
        h.update(np.ascontiguousarray(b[k]).tobytes())
    h.update("\n".join(map(str, b["keys"])).encode())
    return h.hexdigest()


def load(path: str) -> dict[str, Any]:
    z = np.load(path, allow_pickle=False)
    return {k: z[k] for k in z.files}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="train")
    ap.add_argument("--source", default="sprint")
    ap.add_argument("--days", default="")
    ap.add_argument("--merge", nargs="*")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.merge:
        b = merge([load(p) for p in a.merge])
    else:
        b = build(a.split, a.source, [d for d in a.days.split(",") if d] or None)
    np.savez(a.out, **b)
    info = {
        "periods": int(b["tgt"].shape[0]),
        "spans": int(b["spans"].shape[0]),
        "sha256": digest(b),
    }
    Path(a.out + ".json").write_text(json.dumps(info, indent=1) + "\n")
    print(json.dumps(info))


if __name__ == "__main__":
    main()
