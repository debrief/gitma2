"""``tma2-hpredict``: the Gate H estimators on one split (spec 010 contracts/cli.md).

Kinds (``headroom.estimators``): ``nominal`` (the plain solve), ``robust`` (the classical robust
control), ``attainable`` and ``realisation`` (the oracle ceilings). ``--segmentation truth`` uses
the true manoeuvres (the gated comparison); ``c2`` uses the classical C″ hand-over (C with the zig
veto and the fixed fade of the Gate H plan), C being run at the nominal σ.

Only the ceilings read the mismatch truth: they refuse to run without ``--mismatch-truth`` on a
split that carries a mismatch, and every other kind refuses to be given it. On a split without a
mismatch the ceilings are the plain solve (the existing oracle), and take no truth file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from tma2.data.provenance import read_git_provenance

CHUNK = 16  # as cli.segment, so C's segmentation is the one tma2-g2predict computes
KNOTS = 12
KIND_NAMES = {0: "steady", 1: "transition", 2: "unknown"}

Task = list[tuple[int, int, list[dict[str, Any]], Any]]


def load_truth(path: str, pack: str) -> tuple[dict[str, Any], Any, Any]:
    """(meta, eng, outlier) of a truth side file, checked against the pack it belongs to."""
    import numpy as np

    from tma2.data.dataset import mismatch_truth_digest
    from tma2.data.f32pack import read_pack_header

    z = np.load(path)
    meta = json.loads(str(z["meta"]))
    hdr = read_pack_header(pack)
    bad = []
    if hdr.mismatch is None:
        bad.append("the split carries no mismatch")
    elif meta["condition"]["id"] != hdr.mismatch.id:
        bad.append("condition differs")
    for key, want in (
        ("dataset_seed", hdr.dataset_seed),
        ("split", str(hdr.split.value if hasattr(hdr.split, "value") else hdr.split)),
        ("index_start", hdr.index_start),
        ("scenario_count", hdr.scenario_count),
        ("generator_git_commit", hdr.generator_git_commit),
    ):
        if meta.get(key) != want:
            bad.append(f"{key} differs")
    if meta["truth_sha256"] != mismatch_truth_digest(z["eng"], z["comp"], z["outlier"]):
        bad.append("truth digest does not match its arrays")
    if bad:
        raise ValueError(f"{path} is not the truth of {pack}: " + "; ".join(bad))
    return meta, z["eng"], z["outlier"]


def c2_parameters(c2: dict[str, Any]) -> dict[str, Any]:
    """C's frozen parameters from the file the plan names, checked against the plan's digest."""
    from tma2.cli.segment import params_digest
    from tma2.types.generated.tma import SegmentParameters

    raw = json.loads(Path(c2["parameters_from"]).read_text())["segmenter"]["parameters"]
    if params_digest(SegmentParameters.model_validate(raw)) != c2["parameters_sha256"]:
        raise ValueError(
            f"{c2['parameters_from']}: not the plan's C parameters (parameters_sha256)"
        )
    out: dict[str, Any] = raw
    return out


def _save_segs(path: Path, ords: list[int], sg: list[dict[int, list[Any]]]) -> None:
    """One chunk's segmentations, so that further runs on the same shard that use the same
    segmenter do not repeat it (spec 038). Written whole, then renamed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "ordinals": ords,
        "segs": [{str(k): [list(iv) for iv in ivs] for k, ivs in g.items()} for g in sg],
    }
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(body))
    tmp.replace(path)


def _load_segs(path: Path, ords: list[int]) -> list[dict[int, list[Any]]]:
    from tma2.segment import Interval

    body = json.loads(path.read_text())
    if body["ordinals"] != ords:
        raise ValueError(f"{path}: a cache of other scenarios")
    return [
        {
            int(k): [Interval(int(a), int(b), int(c), bool(o)) for a, b, c, o in ivs]
            for k, ivs in g.items()
        }
        for g in body["segs"]
    ]


def _task(args: tuple[Any, ...]) -> Task:
    import numpy as np
    import torch

    from tma2.cli.oracle import empty_row
    from tma2.gate2.inputs import prefix_inputs
    from tma2.gate2.predict import _row, veto_segmentations
    from tma2.headroom.estimators import RobustSettings, Truth, estimate
    from tma2.headroom.gls import WhitenedLayer
    from tma2.physics.layer import PhysicsLayer
    from tma2.physics.segmentation import LayerInputs
    from tma2.references.classical import BearingData, bearing_data_from_arrays
    from tma2.segment.score import g5_rows, iter_selected
    from tma2.segment.score import oracle as oracle_inputs
    from tma2.types.generated.tma import SegmentParameters

    path, start, count, kind, seg, c2, settings, truth, index_start, plain, batch, prior = args
    torch.set_num_threads(1)
    torch.set_default_dtype(torch.float64)
    data: list[BearingData] = []
    metas, rows, ords = [], [], []
    for j, m, own, _tgt, obs in iter_selected(path, start, count):
        d = bearing_data_from_arrays(m, own, obs)
        ks = g5_rows(m, d.n)
        if ks:
            data.append(d)
            metas.append(m)
            rows.append(ks)
            ords.append(j)
    if not data:
        return []
    r_max = max(d.n for d in data)
    out = [[empty_row(d, k) for k in ks] for d, ks in zip(data, rows, strict=True)]
    if prior is not None and prior.get("cut"):  # spec 039: the time-late control cut at row k
        from tma2.headroom.cut import cut_state

        cut_cfg = prior["cut"] if isinstance(prior["cut"], dict) else None
        for i, (d, ks) in enumerate(zip(data, rows, strict=True)):
            warm = None
            for q, k in enumerate(ks):
                if cut_cfg is None:
                    got = cut_state(d, k)
                else:  # spec 041: the declaration and the search as settings (headroom/hard.py)
                    from tma2.headroom import hard

                    sc = cut_cfg.get("search") or {}
                    rec = hard.cut_path(
                        d, k,
                        hard.Search(steps=sc.get("steps"), candidates=sc.get("candidates"),
                                    priors=tuple(sc.get("priors", ("v3", "broad"))),
                                    warm=bool(sc.get("warm"))),
                        warm,
                    )  # fmt: skip
                    got = None
                    warm = None
                    if rec is not None:
                        if cut_cfg.get("follow"):  # spec 042 (headroom/follow.py)
                            from tma2.headroom import follow

                            rec.update(follow.error_state(d, k))
                            ix = follow.declare(rec, follow.Follow.of(cut_cfg["follow"]))
                        else:
                            gate = tuple(cut_cfg["gate"]) if cut_cfg.get("gate") else None
                            ix = hard.declare(rec, float(cut_cfg.get("margin", 1.0)),
                                              float(cut_cfg.get("quiet", 0.01)), gate)  # fmt: skip
                        # the next row's warm start is the history this setting declared
                        warm = rec["warm"][ix]
                        h = rec["path"][ix]
                        if all(np.isfinite(h["state"])):
                            got = (np.asarray(h["state"]), hard.read_out(h, d, k), h["spans"])
                if got is not None:
                    out[i][q] = _row(d, k, got[0], got[1], True, None)
                    out[i][q]["declared_manoeuvres"] = len(got[2])
                    out[i][q]["declared_spans"] = got[2]
        return [(j, int(m["index"]), r, None) for j, m, r in zip(ords, metas, out, strict=True)]
    items: list[tuple[BearingData, int, LayerInputs]] = []
    where: list[tuple[int, int]] = []
    variant = prior.get("variant") if prior is not None else None
    clipped = [0] * len(data)
    if variant is not None:
        from tma2.headroom.variants import alter
    if seg in ("c2", "c2r"):
        p = SegmentParameters.model_validate(c2["parameters"])
        seg_data = data
        if c2.get("segments_from"):
            # The segmentation is computed on another split of the same seed (the clean
            # bearings) and applied to this split's bearings (spec 011 FR-003; a diagnostic).
            other = {
                j: bearing_data_from_arrays(m, own, obs)
                for j, m, own, _tgt, obs in iter_selected(c2["segments_from"], start, count)
            }
            seg_data = [other[j] for j in ords]
            if any(a.n != b.n or a.index != b.index for a, b in zip(seg_data, data, strict=True)):
                raise ValueError("--segments-from: not the same scenarios as --in")
        if c2.get("edit"):  # spec 038: the segmenter sees edited bearings; the solve does not
            from tma2.headroom.edit import Edit, edited

            cfg = Edit(**c2["edit"])
            seg_data = [edited(d, ks, cfg)[0] for d, ks in zip(seg_data, rows, strict=True)]
        cache = None
        if c2.get("cache"):
            cache = Path(c2["cache"]) / f"{c2['cache_key']}-{start}-{count}.json"
        if cache is not None and cache.exists():
            sg = _load_segs(cache, ords)
        elif seg == "c2r":
            from tma2.gate2.predict import zig_veto_evidence
            from tma2.segment.robust import RobustConfirm, robust_segmentations

            ev = [zig_veto_evidence(d, int(c2["window"])) for d in seg_data]
            sg, _ = robust_segmentations(seg_data, rows, p, RobustConfirm(**c2["cr"]), ev)
        else:
            sg = veto_segmentations(seg_data, rows, p, int(c2["window"]))
        if cache is not None and not cache.exists():
            _save_segs(cache, ords, sg)
        fade = c2["fade"]
    for i, (d, m, ks) in enumerate(zip(data, metas, rows, strict=True)):
        for q, k in enumerate(ks):
            if seg == "truth":
                mv = m
                if variant is not None:  # spec 040 E3: the true structure, altered (an oracle)
                    cs = None
                    if "min_cost" in variant:
                        cs = variant["costs"].get(str(ords[i]), {}).get(str(k))
                    spans, nclip = alter(
                        m.get("manoeuvres") or [], d.n, float(d.t[1] - d.t[0]), variant, ords[i], cs
                    )
                    clipped[i] = max(clipped[i], nclip)
                    mv = {**m, "manoeuvres": spans}
                inp = oracle_inputs(ords[i], mv, d, k)
            else:
                ivs = sg[i].get(k)
                inp = None
                if ivs is not None:
                    inp = prefix_inputs(d, k, ivs, c2["mode"], c2.get("open_handover"))
                if inp is not None:
                    age = k - np.arange(len(inp.log_weight))
                    add = np.clip(fade[0] - fade[1] * age, -2.0, 2.0)
                    add[age < 0] = 0.0
                    inp.log_weight = inp.log_weight + add
            if inp is not None:
                items.append((d, k, inp))
                where.append((i, q))
    plain_layer = PhysicsLayer(knots=KNOTS)
    layer = WhitenedLayer(knots=KNOTS)
    prior_by: dict[tuple[int, float], dict[str, Any]] = {}
    used_prior: dict[tuple[int, int], bool] = {}
    if prior is not None and prior.get("bounds"):  # spec 040 E3: limits inside the solve
        from tma2.headroom import variants as vr

        blayer = vr.BoundedLayer(knots=KNOTS)
        blayer.speed = tuple(prior["bounds"]["speed_mps"])
        blayer.range0 = tuple(prior["bounds"]["range0_m"])
        blayer.tol = float(prior["bounds"]["tol"])
        layer = blayer
    elif prior is not None and (prior.get("from") or prior.get("static") or prior.get("profile")):
        # spec 037: the hybrid, or the static range-prior comparator; spec 039: the profile
        from tma2.regress import hybrid as hy
        from tma2.sim.geometry import f32

        hlayer = hy.HybridLayer(knots=KNOTS)
        layer = hlayer
        if prior.get("profile"):  # spec 039: the read-out told the generator's priors
            from tma2.headroom import profile as pf

            pcfg = pf.ProfileSettings(**prior["profile"])
            ptable = pf.Prior.load(pcfg.prior)
        if prior.get("from"):
            prior_by = hy.load_prior_rows(prior["from"], set(ords))
    rs = RobustSettings(**settings) if settings is not None else None
    for s in range(0, len(items), batch):
        part = items[s : s + batch]
        reads: list[dict[str, Any] | None] | None = None
        if plain:
            from tma2.cli.oracle import run_layer

            o = run_layer(plain_layer, part, r_max)
        else:
            tr = None
            if truth is not None:
                eng, outlier = truth
                tr = []
                for i, _q in where[s : s + batch]:
                    pos = int(metas[i]["index"]) - index_start
                    tr.append(Truth(eng[pos], outlier[pos, : data[i].n].astype(bool)))
            if prior is not None and prior.get("bounds"):
                vr.set_checks(blayer, part)
                o, _info = estimate(layer, part, kind, r_max, tr, rs)
            elif prior is not None and prior.get("profile"):
                assert rs is not None
                o, reads = pf.profile_estimate(hlayer, part, r_max, rs, pcfg, ptable)
            elif prior is not None and (prior.get("from") or prior.get("static")):
                pr = [
                    hy.prior_rows(
                        d,
                        k,
                        prior_by.get((ords[i], f32(float(d.t[k])))),
                        float(prior["weight"]),
                        tuple(prior["static"]) if prior.get("static") else None,
                    )
                    for (d, k, _), (i, _q) in zip(part, where[s : s + batch], strict=True)
                ]
                hy.set_prior(hlayer, part, pr)
                for (i, q), (_a, _m, u) in zip(where[s : s + batch], pr, strict=True):
                    used_prior[(i, q)] = u
            if reads is None and not (prior is not None and prior.get("bounds")):
                o, _info = estimate(layer, part, kind, r_max, tr, rs)
        for b, (i, q) in enumerate(where[s : s + batch]):
            d, k, _ = part[b]
            st = o.state[b].numpy()
            if np.isfinite(st).all():
                rcs = (float(o.range[b]), float(o.course[b]), float(o.speed[b]))
                out[i][q] = _row(d, k, st, rcs, bool(o.plausible[b]), o.cov[b].numpy())
                if reads is not None:
                    rd = reads[b]
                    out[i][q]["profile_used"] = rd is not None
                    if rd is not None:  # the posterior median replaces the mode; no covariance
                        keep = ("timestamp_s", "converged", "iterations", "profile_used")
                        out[i][q] = {**{c: out[i][q][c] for c in keep}, **rd}
                elif prior is not None and (prior.get("from") or prior.get("static")):
                    out[i][q]["prior_used"] = bool(used_prior.get((i, q), False))
                if variant is not None:
                    out[i][q]["variant_clipped"] = int(clipped[i])
    dump = None
    if seg != "truth" and c2 is not None and c2.get("dump"):
        dump = [
            {
                int(k): [[iv.kind, iv.start, iv.end, bool(iv.open)] for iv in ivs]
                for k, ivs in g.items()
            }
            for g in sg
        ]
    return [
        (j, int(m["index"]), r, None if dump is None else dump[i])
        for i, (j, m, r) in enumerate(zip(ords, metas, out, strict=True))
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tma2-hpredict", description=__doc__)
    ap.add_argument("--in", dest="inp", required=True, help="the split's f32pack")
    ap.add_argument("--kind", required=True)
    ap.add_argument("--segmentation", default="truth", choices=("truth", "c2", "c2r"))
    ap.add_argument("--plan", help="the Gate H plan (robust settings; C'' for --segmentation c2)")
    ap.add_argument("--mismatch-truth", help="the split's truth side file (ceilings only)")
    ap.add_argument(
        "--dump-segmentation", help="c2/c2r: write each prefix's intervals here (ndjson.gz)"
    )
    ap.add_argument("--name", help="the estimator name in the header (default: kind@segmentation)")
    ap.add_argument("--robust-confirm", help="c2r: C-r's settings (a JSON file or object)")
    ap.add_argument(
        "--segments-from",
        help="c2: compute the segmentation on this split of the same seed (a diagnostic)",
    )
    ap.add_argument("--only", help="robust: one fix alone (huber, sigma or whiten)")
    ap.add_argument("--set", action="append", default=[], help="robust: key=value over the plan")
    ap.add_argument("--prior-from", help="hybrid: the regressor's prediction rows on this split")
    ap.add_argument("--prior-weight", type=float, default=1.0, help="multiplies the prior's sds")
    ap.add_argument("--bounds", help="bounded: JSON {ranges: <ranges file>, tol: 0.02}")
    ap.add_argument(
        "--cut",
        help="cut (spec 041): JSON {margin, quiet, gate: [window, threshold], search: {...}}",
    )
    ap.add_argument(
        "--truth-variant",
        help="truth: JSON, one of shift_s, len_s, jitter_s (+seed), min_cost (+costs file)",
    )
    ap.add_argument("--profile", help="profile: headroom.profile.ProfileSettings as JSON")
    ap.add_argument("--prior-static", help="hybrid: instead, 'mean,sd' of a fixed ln range prior")
    ap.add_argument("--edit", help="c2/c2r: the bearings C sees (headroom.edit.Edit as JSON)")
    ap.add_argument(
        "--segments-cache",
        help="c2/c2r: a folder; a segmentation computed with the same settings is reused",
    )
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args(argv)
    from dataclasses import asdict

    from tma2.data.canonical import canonical_json
    from tma2.data.f32pack import read_pack_header
    from tma2.headroom.estimators import KINDS, settings_from
    from tma2.segment.codeid import code_digest
    from tma2.segment.gate import sha256_file
    from tma2.types import SCHEMA_VERSION
    from tma2.types.generated.tma import HeadroomPredictionHeader, RecordKind

    t0 = time.time()
    gp = read_git_provenance()  # before any output
    hdr = read_pack_header(a.inp)
    condition = hdr.mismatch.id if hdr.mismatch is not None else "off"
    ceiling = a.kind in ("attainable", "realisation")
    bad = []
    hybrid = a.kind == "hybrid"
    if hybrid:  # spec 037: the robust solve with a prior (regress/hybrid.py)
        a.kind = "robust"
        if bool(a.prior_from) == bool(a.prior_static):
            bad.append("--kind hybrid needs exactly one of --prior-from and --prior-static")
        if a.prior_weight <= 0:
            bad.append("--prior-weight must be positive")
    bounded = a.kind == "bounded"
    if bounded:  # spec 040: the robust solve with limits on speed and initial range
        a.kind = "robust"
        if not a.bounds:
            bad.append("--kind bounded needs --bounds")
    elif a.bounds:
        bad.append("--bounds is for --kind bounded")
    if a.truth_variant and a.segmentation != "truth":
        bad.append("--truth-variant applies to --segmentation truth")
    cut = a.kind == "cut"
    if cut:  # spec 039: the time-late control on the prefix (headroom/cut.py); no layer settings
        a.kind = "nominal"
        if a.segmentation != "truth" or a.plan:
            bad.append("--kind cut takes no segmentation and no plan")
    elif a.cut:
        bad.append("--cut is for --kind cut")
    profile = a.kind == "profile"
    if profile:  # spec 039: the robust solve read out as a posterior median (headroom/profile.py)
        a.kind = "robust"
        if not a.profile:
            bad.append("--kind profile needs --profile")
    elif a.profile:
        bad.append("--profile is for --kind profile")
    if hybrid:
        pass
    elif a.prior_from or a.prior_static:
        bad.append("--prior-from and --prior-static are for --kind hybrid")
    if a.kind not in KINDS:
        bad.append(f"--kind {a.kind}: expected one of {', '.join(KINDS)}")
    if ceiling and a.segmentation != "truth":
        bad.append("a ceiling uses the true segmentation")
    if ceiling and hdr.mismatch is not None and not a.mismatch_truth:
        bad.append(f"{a.kind} on a mismatch split needs --mismatch-truth")
    if a.mismatch_truth and not ceiling:
        bad.append(f"{a.kind} must not read the mismatch truth")
    if a.mismatch_truth and hdr.mismatch is None:
        bad.append("the split carries no mismatch; a ceiling there is the plain oracle")
    if (a.kind == "robust" or a.segmentation != "truth") and not a.plan:  # profile is robust
        bad.append("--plan is needed for robust and for C's segmentations")
    if a.segments_from and a.segmentation not in ("c2", "c2r"):
        bad.append("--segments-from applies to --segmentation c2 or c2r")
    if (a.segmentation == "c2r") != bool(a.robust_confirm):
        bad.append("--robust-confirm is needed for, and only for, --segmentation c2r")
    if (a.edit or a.segments_cache) and a.segmentation not in ("c2", "c2r"):
        bad.append("--edit and --segments-cache apply to --segmentation c2 or c2r")
    if a.segments_from:
        oh = read_pack_header(a.segments_from)
        same = (oh.dataset_seed, oh.index_start, oh.scenario_count) == (
            hdr.dataset_seed,
            hdr.index_start,
            hdr.scenario_count,
        )
        if not same:
            bad.append("--segments-from: a split of another seed or range")
    if (a.only or a.set) and a.kind != "robust":
        bad.append("--only and --set apply to robust")
    if bad:
        print("\n".join(bad), file=sys.stderr)
        return 2
    plan: dict[str, Any] = {}
    plan_sha = None
    if a.plan:
        raw = Path(a.plan).read_bytes()
        plan, plan_sha = json.loads(raw), hashlib.sha256(raw).hexdigest()
    settings = None
    if a.kind == "robust":
        block = dict(plan["robust"])
        for kv in a.set:
            key, val = kv.split("=", 1)
            block[key] = json.loads(val)
        try:
            settings = asdict(settings_from(block, a.only))
        except (TypeError, ValueError) as e:
            print(f"robust settings: {e}", file=sys.stderr)
            return 2
    prior = None
    settings_hdr = settings
    if hybrid:
        prior = {
            "from": a.prior_from,
            "weight": a.prior_weight,
            "static": [float(v) for v in a.prior_static.split(",")] if a.prior_static else None,
        }
        assert settings is not None
        settings_hdr = {
            **settings,
            "prior_weight": a.prior_weight,
            "prior_static": prior["static"],
            # the prior file differs by shard, so the header names it and does not digest it
            "prior_from": Path(a.prior_from).stem if a.prior_from else None,
        }
    if profile:
        from tma2.headroom.profile import Prior, ProfileSettings

        try:
            pset = asdict(ProfileSettings(**json.loads(a.profile)))
            Prior.load(pset["prior"])
        except (TypeError, ValueError, OSError, KeyError) as e:
            print(f"--profile: {e}", file=sys.stderr)
            return 2
        prior = {"profile": pset}
        assert settings is not None
        settings_hdr = {
            **settings,
            "profile": pset,
            "profile_prior_sha256": hashlib.sha256(Path(pset["prior"]).read_bytes()).hexdigest(),
        }
    if cut:
        prior = {"cut": json.loads(a.cut) if a.cut else True}
        if a.cut:
            settings_hdr = {"cut": prior["cut"]}
    if bounded:
        b = json.loads(a.bounds)
        rg = json.loads(Path(b["ranges"]).read_text())
        bset = {
            "ranges": b["ranges"],
            "speed_mps": [rg["target_speed_mps"]["min"], rg["target_speed_mps"]["max"]],
            "range0_m": [rg["target_range0_m"]["min"], rg["target_range0_m"]["max"]],
            "tol": float(b.get("tol", 0.02)),
        }
        prior = {**(prior or {}), "bounds": bset}
        assert settings is not None
        settings_hdr = {**(settings_hdr or settings), "bounds": bset}
    if a.truth_variant:
        v = json.loads(a.truth_variant)
        vhdr = dict(v)
        if "min_cost" in v:
            raw_c = Path(v["costs"]).read_bytes()
            v["costs"] = json.loads(raw_c)
            vhdr["costs_sha256"] = hashlib.sha256(raw_c).hexdigest()
        prior = {**(prior or {}), "variant": v}
        settings_hdr = {**(settings_hdr or {}), "truth_variant": vhdr}
    c2 = None
    code = None
    cr_json = None
    cr_code = None
    if a.segmentation in ("c2", "c2r"):
        c2 = dict(plan["c2"])
        if a.robust_confirm:
            from tma2.segment.robust import RobustConfirm, robust_code_digest

            txt = a.robust_confirm
            raw_cr = json.loads(txt if txt.lstrip().startswith("{") else Path(txt).read_text())
            try:
                c2["cr"] = asdict(RobustConfirm(**raw_cr))
            except (TypeError, ValueError) as e:
                print(f"--robust-confirm: {e}", file=sys.stderr)
                return 2
            cr_json = json.dumps(c2["cr"], sort_keys=True, separators=(",", ":"))
            cr_code = robust_code_digest()
        if a.edit:
            from tma2.headroom.edit import Edit

            try:
                c2["edit"] = asdict(Edit(**json.loads(a.edit)))
            except (TypeError, ValueError) as e:
                print(f"--edit: {e}", file=sys.stderr)
                return 2
            both = {"edit": c2["edit"], **({"confirm": c2["cr"]} if a.robust_confirm else {})}
            cr_json = json.dumps(both, sort_keys=True, separators=(",", ":"))
        try:
            c2["parameters"] = c2_parameters(c2)
        except ValueError as e:
            print(str(e), file=sys.stderr)
            return 2
        if a.segments_from:
            c2["segments_from"] = a.segments_from
        c2["dump"] = bool(a.dump_segmentation)
        code = code_digest()
        if a.segments_cache:
            key = [
                sha256_file(a.inp),
                sha256_file(a.segments_from) if a.segments_from else None,
                a.segmentation,
                c2.get("cr"),
                c2.get("edit"),
                c2["parameters_sha256"],
                int(c2["window"]),
                code,
            ]
            c2["cache"] = a.segments_cache
            c2["cache_key"] = hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[
                :24
            ]
        if code != c2["code_sha256"]:
            print(
                "this checkout's segmenter code is not the plan's C (code_sha256)", file=sys.stderr
            )
            return 2
    truth = None
    truth_sha = None
    if a.mismatch_truth:
        try:
            meta, eng, outlier = load_truth(a.mismatch_truth, a.inp)
        except (ValueError, OSError, KeyError) as e:
            print(str(e), file=sys.stderr)
            return 2
        truth, truth_sha = (eng, outlier), meta["truth_sha256"]
    plain = ceiling and hdr.mismatch is None
    name = f"{a.kind}{'-' + a.only if a.only else ''}@{a.segmentation}"
    seg_from = None
    if a.segments_from:
        oc = read_pack_header(a.segments_from).mismatch
        seg_from = oc.id if oc is not None else "off"
        name += f"<{seg_from}"
    name = a.name or name
    h = HeadroomPredictionHeader(
        record=RecordKind.header,
        schema_version=SCHEMA_VERSION,
        estimator=name,
        mode="per_timestep",
        kind="hybrid"
        if hybrid
        else "profile"
        if profile
        else "cut"
        if cut
        else "bounded"
        if bounded
        else a.kind,
        segmentation="none" if cut else a.segmentation,
        segments_from=seg_from,
        segmenter_settings=cr_json,
        robust_code_sha256=cr_code,
        condition=condition,
        dataset_digest=sha256_file(a.inp),
        truth_sha256=truth_sha,
        settings=json.dumps(settings_hdr, sort_keys=True, separators=(",", ":"))
        if settings_hdr
        else None,
        plan_sha256=plan_sha,
        code_sha256=code,
        knots=KNOTS,
        ordinal_start=a.start,
        ordinal_count=a.count,
        git_commit=gp.commit,
        git_dirty=gp.dirty,
    ).model_dump(mode="json", exclude_none=True)
    chunks = [
        (
            a.inp,
            s,
            min(CHUNK, a.start + a.count - s),
            a.kind,
            a.segmentation,
            c2,
            settings,
            truth,
            hdr.index_start,
            plain,
            a.batch,
            prior,
        )
        for s in range(a.start, a.start + a.count, CHUNK)
    ]
    recs: Task = []
    if a.workers <= 1:
        for ch in chunks:
            recs += _task(ch)
    else:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for part in ex.map(_task, chunks):
                recs += part
                print(f"{len(recs)} scenarios [{time.time() - t0:.0f} s]", flush=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(canonical_json(h) + "\n")
        for j, index, rows, _seg in sorted(recs, key=lambda r: r[0]):
            f.write(
                canonical_json(
                    {
                        "record": "prediction",
                        "ordinal": j,
                        "scenario_index": index,
                        "estimator": name,
                        "mode": "per_timestep",
                        "rows": rows,
                    }
                )
                + "\n"
            )
    if a.dump_segmentation:
        import gzip

        dp = Path(a.dump_segmentation)
        dp.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(dp, "wt", encoding="utf-8") as g:
            for j, index, _rows, seg in sorted(recs, key=lambda r: r[0]):
                for k, ivs in sorted((seg or {}).items()):
                    rec = {
                        "record": "segmentation",
                        "ordinal": j,
                        "scenario_index": index,
                        "vessel": "target",
                        "prefix_row": k,
                        "intervals": [
                            {
                                "kind": KIND_NAMES[kind],
                                "start_index": s0,
                                "end_index": e0,
                                "open": op,
                            }
                            for kind, s0, e0, op in ivs
                        ],
                    }
                    g.write(json.dumps(rec) + "\n")
    print(f"wrote {out}: {len(recs)} scenarios [{time.time() - t0:.0f} s]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
