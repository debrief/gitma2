"""``tma2-tlsolve``: one shard of Gate T's systems (spec 013): C″ read as a track, the evidence
search with its candidate tracks, and the true-history reference, on periods cut from the
given split. Writes ``<out>.npz`` (errors at the scored rows) and ``<out>.json`` (header and
one record per period)."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

SEARCH_FILES = (
    "arc.py",
    "bound.py",
    "periods.py",
    "points.py",
    "prior.py",
    "retest.py",
    "run.py",
    "score.py",
    "search.py",
    "systems.py",
    "track.py",
)


STUDY_FILES = (
    "controls.py",
    "counts.py",
    "run2.py",
    "smooth.py",
    "thin.py",
)  # spec 014's additions
REPAIR_FILES = (*STUDY_FILES, "match.py", "run3.py")  # spec 015
CONTROL_FILES = (*REPAIR_FILES, "corr.py", "hedge.py", "learned.py", "run4.py")  # spec 016
SHIFT_FILES = (*CONTROL_FILES, "detect.py", "run5.py")  # spec 017
ADAPT_FILES = (*CONTROL_FILES, "detect.py", "adapt.py", "run6.py")  # spec 018
LADDER_FILES = (*CONTROL_FILES, "adapt.py", "run7.py")  # spec 019
JOIN_FILES = (*CONTROL_FILES, "layout.py", "run8.py")  # spec 025
CARRY_FILES = (*JOIN_FILES, "carry.py", "run9.py")  # spec 026
CPRIOR_FILES = (*CARRY_FILES, "cprior.py", "run10.py")  # spec 028
REPAIR4_FILES = (*CONTROL_FILES, "carry.py", "ctl2.py", "evidence4.py", "run16.py")  # spec 044
ROBUST_FILES = (*CONTROL_FILES, "carry.py", "ctlr.py", "robust.py", "run12.py")  # spec 045
PROPOSER_FILES = (*CONTROL_FILES, "carry.py", "run13.py")  # learned proposer, development
STATEMENT_FILES = (*CONTROL_FILES, "carry.py", "unc.py", "run14.py")  # spec 046
ADVICE_FILES = (*CONTROL_FILES, "carry.py", "unc.py", "advice.py", "run15.py")  # spec 047
WANDER_FILES = (*CONTROL_FILES, "carry.py", "wander.py", "run11.py")  # spec 052


def search_code_digest(extra: tuple[str, ...] = ()) -> str:
    """SHA-256 over the time-late modules, in name order (``extra``: spec 014's modules)."""
    root = Path(__file__).resolve().parents[1] / "timelate"
    h = hashlib.sha256()
    for name in sorted(SEARCH_FILES + extra):
        h.update(name.encode())
        h.update((root / name).read_bytes())
    return h.hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tma2-tlsolve", description=__doc__)
    ap.add_argument(
        "--in", dest="inp", required=True, help="the split's f32pack (unused for a real split)"
    )
    ap.add_argument("--plan", required=True)
    ap.add_argument("--split", required=True, help="the plan's split name (for the header)")
    ap.add_argument("--start", type=int, default=0, help="first σ = 1° ordinal")
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--out", required=True, help="output prefix")
    ap.add_argument("--thin", help="spec 014: overrides the plan's settings.thinning")
    ap.add_argument(
        "--learned",
        action="append",
        default=[],
        metavar="NAME=SHARD",
        help="a tma2-tlpredict shard (without .npz) scored as NAME and NAME-arc (runner run4)",
    )
    ap.add_argument("--systems", help="spec 014: overrides the plan's settings.systems")
    a = ap.parse_args(argv)
    from tma2.data.provenance import read_git_provenance

    g = read_git_provenance()  # before any output
    import numpy as np
    import torch

    from tma2.cli.controls import parse_ekf_name
    from tma2.data.canonical import canonical_json
    from tma2.data.f32pack import read_pack_header
    from tma2.detect.controls import parse_imm_name
    from tma2.segment.gate import sha256_file
    from tma2.timelate.periods import iter_periods
    from tma2.timelate.prior import ManoeuvrePrior
    from tma2.timelate.run import run_shard
    from tma2.timelate.systems import c_parameters
    from tma2.types.generated.tma import RecordKind, TimeLateShardHeader
    from tma2.types.generated.version import SCHEMA_VERSION

    torch.set_default_dtype(torch.float64)
    plan = json.loads(Path(a.plan).read_text())
    if a.split not in plan["splits"]:
        raise SystemExit(f"split {a.split!r} is not in {a.plan}")
    prior = ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()))
    c_params, c2 = c_parameters(plan["gh_plan"])
    # spec 025 lays whole engagements out as periods and gaps itself
    whole = bool(plan["splits"][a.split].get("whole", False)) or plan.get("runner") in (
        "run8",
        "run9",
        "run10",
    )
    long_cfg = plan["splits"][a.split].get("long")
    real_cfg = plan["splits"][a.split].get("real")  # spec 049: real AIS targets or twins
    if real_cfg:
        from tma2.real.split import periods as real_periods

        ecfg = json.loads(Path(real_cfg["engage"]).read_text())
        rng_r = json.loads(Path(ecfg["target_ranges"]).read_text())
        periods = real_periods(
            real_cfg["split"],
            real_cfg["kind"],
            a.start,
            a.count,
            ecfg,
            rng_r,
            int(real_cfg.get("stride", 1)),
            str(real_cfg.get("source", "049")),
            real_cfg.get("bank"),
            real_cfg.get("twin_ranges"),
        )
    elif long_cfg:  # whole engagements from the long simulator (its config names the seed)
        from tma2.long.sim import generate as long_generate
        from tma2.long.timelate import period_of

        cfg = json.loads(Path(long_cfg).read_text())
        rng_l = json.loads(Path(cfg["target_ranges"]).read_text())
        hours = float(cfg["hours"][0])
        periods = []
        for i in range(a.start, a.start + a.count):
            e = long_generate(int(cfg["seed"]), i, hours, cfg, rng_l)
            periods.append(period_of(e, 0, e.samples, i))
    else:
        periods = list(iter_periods(a.inp, a.start, a.count, whole=whole))
    if not periods:
        raise SystemExit(f"no σ = 1° periods at {a.start} in {a.inp}")
    refs = plan.get("references") or {}
    imm = parse_imm_name(refs["imm"]) if refs.get("imm") else None
    ekf = parse_ekf_name(refs["ekf"]) if refs.get("ekf") else None
    run16 = plan.get("runner") == "run16"
    run12 = plan.get("runner") == "run12"
    run13 = plan.get("runner") == "run13"
    run14 = plan.get("runner") == "run14"
    run15 = plan.get("runner") == "run15"
    run5 = plan.get("runner") == "run5"
    run11 = plan.get("runner") == "run11"
    run6 = plan.get("runner") == "run6"
    run7 = plan.get("runner") == "run7"
    run10 = plan.get("runner") == "run10"
    run9 = plan.get("runner") == "run9" or run10
    run8 = plan.get("runner") == "run8" or run9
    run4 = plan.get("runner") == "run4" or run5 or run6 or run7 or run8 or run11
    run3 = plan.get("runner") == "run3"
    run2 = plan.get("runner") == "run2" or run3
    if run4 and plan["splits"][a.split].get("systems"):  # a split's own controls
        plan["settings"]["systems"] = list(plan["splits"][a.split]["systems"])
    if a.thin:
        plan["settings"]["thinning"] = a.thin
    if a.systems:
        plan["settings"]["systems"] = a.systems.split(",")
    extra: dict[str, Any] = {}
    if run15:  # spec 047: ctl's advice, scored by a continuation simulator (development)
        from tma2.timelate.run15 import run_shard15

        if a.learned:
            raise SystemExit("runner run15 takes no --learned")
        priors15 = {
            "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
            "broad": ManoeuvrePrior.from_ranges(
                json.loads(Path(plan["prior_broad"]).read_text()), 3
            ),
        }
        arrays, recs = run_shard15(periods, priors15, c_params, c2, plan["settings"])
        extra = {
            "runner": "run15",
            "prior_kinds": canonical_json(
                {"v3": sha256_file(plan["prior"]), "broad": sha256_file(plan["prior_broad"])}
            ),
            "thinning": "none",
            "condition": str(plan["splits"][a.split].get("condition", "clean")),
        }
    elif run14:  # spec 046: ctl with what a statement of its uncertainty reads
        from tma2.timelate.run14 import run_shard14

        if a.learned:
            raise SystemExit("runner run14 takes no --learned")
        priors14 = {
            "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
            "broad": ManoeuvrePrior.from_ranges(
                json.loads(Path(plan["prior_broad"]).read_text()), 3
            ),
        }
        arrays, recs = run_shard14(periods, priors14, c_params, c2, plan["settings"])
        extra = {
            "runner": "run14",
            "prior_kinds": canonical_json(
                {"v3": sha256_file(plan["prior"]), "broad": sha256_file(plan["prior_broad"])}
            ),
            "thinning": "none",
            "condition": str(plan["splits"][a.split].get("condition", "clean")),
        }
    elif run13:  # a learned proposer as a third start of ctl's search (development)
        from tma2.timelate.run13 import run_shard13

        if not a.learned:
            raise SystemExit("runner run13 needs --learned")
        priors13 = {
            "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
            "broad": ManoeuvrePrior.from_ranges(
                json.loads(Path(plan["prior_broad"]).read_text()), 3
            ),
        }
        shards13 = dict(x.split("=", 1) for x in a.learned)
        learned13 = {k: dict(np.load(f"{v}.npz")) for k, v in shards13.items()}
        arrays, recs = run_shard13(periods, priors13, c_params, c2, plan["settings"], learned13)
        extra = {
            "runner": "run13",
            "prior_kinds": canonical_json(
                {
                    "learned": sorted(shards13),
                    "v3": sha256_file(plan["prior"]),
                    "broad": sha256_file(plan["prior_broad"]),
                }
            ),
            "thinning": "none",
            "condition": str(plan["splits"][a.split].get("condition", "clean")),
        }
    elif run12:  # spec 045: ctl with each bearing-error model inside its search
        from tma2.timelate.run12 import run_shard12

        if a.learned:
            raise SystemExit("runner run12 takes no --learned")
        priors12 = {
            "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
            "broad": ManoeuvrePrior.from_ranges(
                json.loads(Path(plan["prior_broad"]).read_text()), 3
            ),
        }
        variants12 = {k: list(r) for k, r in plan["variants"].items()}
        arrays, recs = run_shard12(periods, priors12, variants12, c_params, c2, plan["settings"])
        extra = {
            "runner": "run12",
            "prior_kinds": canonical_json(
                {
                    "variants": plan["variants"],
                    "v3": sha256_file(plan["prior"]),
                    "broad": sha256_file(plan["prior_broad"]),
                }
            ),
            "thinning": "none",
            "condition": str(plan["splits"][a.split].get("condition", "clean")),
        }
    elif run16:  # spec 044 (developed as 042): ctl under each of prior version 4's repairs
        from tma2.timelate.run16 import run_shard11 as run_shard16
        from tma2.timelate.run16 import variant_priors

        if a.learned:
            raise SystemExit("runner run16 takes no --learned")
        ranges = json.loads(Path(plan["prior"]).read_text())
        broad = json.loads(Path(plan["prior_broad"]).read_text())
        variants = {k: variant_priors(ranges, broad, list(r)) for k, r in plan["variants"].items()}
        arrays, recs = run_shard16(periods, variants, c_params, c2, plan["settings"])
        extra = {
            "runner": "run16",
            "prior_kinds": canonical_json(
                {
                    "variants": plan["variants"],
                    "v3": sha256_file(plan["prior"]),
                    "broad": sha256_file(plan["prior_broad"]),
                }
            ),
            "thinning": "none",
            "condition": str(plan["splits"][a.split].get("condition", "clean")),
        }
    elif run4:
        from tma2.timelate.run4 import run_shard4

        priors = {
            "v3": ManoeuvrePrior.from_ranges(json.loads(Path(plan["prior"]).read_text()), 3),
            "broad": ManoeuvrePrior.from_ranges(
                json.loads(Path(plan["prior_broad"]).read_text()), 3
            ),
        }
        shards = dict(x.split("=", 1) for x in a.learned)
        learned = {k: dict(np.load(f"{v}.npz")) for k, v in shards.items()}
        if run5:
            from tma2.timelate.run5 import run_shard5

            if imm is None or ekf is None or learned:
                raise SystemExit("runner run5 needs the plan's IMM and EKF and takes no --learned")
            sp = plan["splits"][a.split]
            priors["true"] = ManoeuvrePrior.from_ranges(
                json.loads(Path(sp["ranges"]).read_text()), 3
            )
            settings = {**plan["settings"], "edited_reference": bool(sp.get("edited_reference"))}
            arrays, recs = run_shard5(periods, priors, c_params, c2, settings, imm, ekf)
        elif run11:
            from tma2.timelate.run11 import run_shard11
            from tma2.timelate.wander import WanderModel

            if imm is None or ekf is None or learned:
                raise SystemExit("runner run11 needs the plan's IMM and EKF and takes no --learned")
            model = WanderModel.from_bank(plan["wander"]["bank_json"])
            arrays, recs = run_shard11(
                periods, priors, c_params, c2, plan["settings"], imm, ekf, model
            )
        elif run8:
            from tma2.timelate.run8 import run_shard8
            from tma2.timelate.run9 import run_shard9
            from tma2.timelate.run10 import run_shard10

            if learned:
                raise SystemExit("runners run8 and run9 take no --learned")
            shard = run_shard10 if run10 else (run_shard9 if run9 else run_shard8)
            arrays, recs = shard(periods, priors, c_params, c2, plan["settings"])
        elif run7:
            from tma2.timelate.adapt import family as family7
            from tma2.timelate.run7 import ladder, run_shard7

            if learned:
                raise SystemExit("runner run7 takes no --learned")
            sp = plan["splits"][a.split]
            true7 = ManoeuvrePrior.from_ranges(json.loads(Path(sp["ranges"]).read_text()), 3)
            priors.update(ladder(priors["broad"], true7))
            for m in plan["ladder"].get("members", []):
                fam7 = family7(
                    priors["broad"], [m["leg_mean_s"]], [m["sd_ratio"]], [m["angle_max_deg"]]
                )
                priors.update({f"mem-{k}": v for k, v in fam7.items()})
            arrays, recs = run_shard7(periods, priors, c_params, c2, plan["settings"])
        elif run6:
            from tma2.timelate.adapt import family
            from tma2.timelate.run6 import run_shard6

            if learned:
                raise SystemExit("runner run6 takes no --learned")
            sp = plan["splits"][a.split]
            if not sp.get("no_true"):  # a quiet split's own statistics allow no manoeuvre
                priors["true"] = ManoeuvrePrior.from_ranges(
                    json.loads(Path(sp["ranges"]).read_text()), 3
                )
            ad = plan["adaptive"]
            fam = family(
                priors["broad"],
                [float(x) for x in ad["leg_means_s"]],
                [float(x) for x in ad["leg_sd_ratios"]],
                [float(x) for x in ad["angle_max_deg"]],
            )
            priors.update(fam)
            settings = {
                **plan["settings"],
                "member_weights": ad.get("member_weights") or {},
                "search_members": list(ad["search_members"]),
                "member_keys": canonical_json(sorted(fam)),
            }
            arrays, recs = run_shard6(periods, priors, c_params, c2, settings)
        else:
            arrays, recs = run_shard4(periods, priors, c_params, c2, plan["settings"], learned)
        extra_learned = {
            k: json.loads(Path(f"{v}.json").read_text())["header"] for k, v in shards.items()
        }
        extra = {
            "runner": plan.get("runner", "run4"),
            "prior_kinds": canonical_json(
                {"v3": [3, plan["prior"]], "broad": [3, sha256_file(plan["prior_broad"])]}
            ),
            "thinning": "none",
            "condition": str(plan["splits"][a.split].get("condition", "clean")),
        }
    elif run3:
        from tma2.timelate.run3 import run_shard3

        ranges = json.loads(Path(plan["prior"]).read_text())
        kinds = {
            "v2": (2, "annex-b"),
            "v3": (3, "annex-b"),
            "flat3": (3, "flat"),
            "mix3": (3, "mix"),
        }
        priors = {k: ManoeuvrePrior.from_ranges(ranges, *vk) for k, vk in kinds.items()}
        arrays, recs = run_shard3(periods, priors, c_params, c2, plan["settings"])
        extra = {
            "runner": "run3",
            "prior_kinds": canonical_json({k: list(vk) for k, vk in kinds.items()}),
            "thinning": "none",
            "condition": str(plan["splits"][a.split].get("condition", "clean")),
        }
    elif run2:
        from tma2.timelate.run2 import run_shard2

        ranges = json.loads(Path(plan["prior"]).read_text())
        kinds = {"v1": (1, "annex-b"), "v2": (2, "annex-b"), "flat": (2, "flat"), "mix": (2, "mix")}
        priors = {k: ManoeuvrePrior.from_ranges(ranges, *vk) for k, vk in kinds.items()}
        arrays, recs = run_shard2(periods, priors, c_params, c2, plan["settings"], ekf)
        extra = {
            "runner": "run2",
            "prior_kinds": canonical_json({k: list(vk) for k, vk in kinds.items()}),
            "thinning": str(plan["settings"].get("thinning", "none")),
            "condition": str(plan["splits"][a.split].get("condition", "clean")),
        }
    else:
        arrays, recs = run_shard(periods, prior, c_params, c2, plan["settings"], imm, ekf)
    if real_cfg:  # no pack: the committed raw subset and the engagement seed
        from tma2.real.split import manifest_digest

        data_seed = int(ecfg["seed"])
        data_digest = manifest_digest(source=str(real_cfg.get("source", "049")))
    else:
        data_seed, data_digest = int(read_pack_header(a.inp).dataset_seed), sha256_file(a.inp)
    header = TimeLateShardHeader(
        record=RecordKind.header,
        schema_version=SCHEMA_VERSION,
        plan_sha256=sha256_file(a.plan),
        split=a.split,
        dataset_digest=data_digest,
        seed=data_seed,
        ordinal_start=a.start,
        ordinal_count=len(periods),
        c_code_sha256=str(c2.get("code_sha256", "")),
        search_code_sha256=search_code_digest(
            ADVICE_FILES
            if run15
            else STATEMENT_FILES
            if run14
            else PROPOSER_FILES
            if run13
            else ROBUST_FILES
            if run12
            else REPAIR4_FILES
            if run16
            else (
                WANDER_FILES
                if run11
                else CPRIOR_FILES
                if run10
                else CARRY_FILES
                if run9
                else JOIN_FILES
                if run8
                else LADDER_FILES
                if run7
                else (ADAPT_FILES if run6 else (SHIFT_FILES if run5 else CONTROL_FILES))
            )
            if run4
            else (REPAIR_FILES if run3 else (STUDY_FILES if run2 else ()))
        ),
        prior_sha256=sha256_file(plan["prior"]),
        settings=canonical_json(plan["settings"]),
        git_commit=g.commit,
        git_dirty=g.dirty,
        **extra,
    )
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = dict(arrays)
    np.savez_compressed(f"{out}.npz", **payload)
    doc: dict[str, Any] = {"header": header.model_dump(mode="json"), "periods": recs}
    if run4 and a.learned:
        doc["learned"] = extra_learned
    Path(f"{out}.json").write_text(json.dumps(doc) + "\n")
    print(f"{len(periods)} periods, {arrays['period'].size} scored rows -> {out}.npz, {out}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
