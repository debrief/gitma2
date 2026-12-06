"""``tma2-tlscore``: Gate T's readings from the shards of one run (spec 013). Merges each
split's shards, summarises every system (median over periods of the period's median error on
determined rows; efficiency against the bound), the ratios the gate reads, the candidate
tracks' reliability, and the checks. Exit 3 when ``--gate`` is given and a check fails."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tma2-tlscore", description=__doc__)
    ap.add_argument("--shards", required=True, help="directory of <split>.<shard>.npz/.json")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument(
        "--controls-record",
        help="spec 016 FR-014: the committed validation record of the classical controls; "
        "required before any learned track is scored",
    )
    ap.add_argument("--gate", action="store_true", help="exit 3 if a pass/fail check fails")
    ap.add_argument(
        "--tuned",
        help="spec 045 (runner run12): a tuning run's summary.json whose chosen declarations "
        "are read as each system's own (default: tuned on this run's own periods, a label only)",
    )
    a = ap.parse_args(argv)
    from tma2.data.provenance import read_git_provenance

    g = read_git_provenance()
    import numpy as np

    from tma2.segment.gate import sha256_file
    from tma2.timelate.gate import candidate_reading, period_medians, ratio, verdicts
    from tma2.timelate.score import COLS, UNDETERMINED, Q

    plan = json.loads(Path(a.plan).read_text())
    digest = sha256_file(a.plan)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    reading: dict[str, Any] = {}
    any_learned = False
    if plan.get("runner") in ("run8", "run9", "run10"):
        return _joined(a, plan, digest, g, out)
    if plan.get("runner") in ("run16", "run13"):
        return _repairs(a, plan, digest, g, out)
    if plan.get("runner") == "run12":
        return _robust(a, plan, digest, g, out)
    if plan.get("runner") == "run14":
        return _statement(a, plan, digest, g, out)
    if plan.get("runner") == "run15":
        return _advice(a, plan, digest, g, out)
    shifted = plan.get("runner") == "run5"
    adaptive = plan.get("runner") == "run6"
    laddered = plan.get("runner") == "run7"
    controls = plan.get("runner") in ("run4", "run11") or shifted or adaptive or laddered
    repair = plan.get("runner") == "run3" or controls
    study = plan.get("runner") == "run2" or repair
    for split in plan["splits"]:
        files = sorted(
            Path(a.shards).glob(f"{split}.*.json"), key=lambda p: int(p.name.split(".")[1])
        )
        if not files:
            continue
        periods: list[dict[str, Any]] = []
        headers = []
        learned_here = False
        arrays: dict[str, list[np.ndarray]] = {}
        for f in files:
            j = json.loads(f.read_text())
            if j["header"]["plan_sha256"] != digest:
                raise SystemExit(f"{f}: made with another plan ({j['header']['plan_sha256'][:8]})")
            headers.append(j["header"])
            learned_here = learned_here or bool(j.get("learned"))
            periods += j["periods"]
            z = np.load(f.with_suffix(".npz"))
            for k in z.files:
                arrays.setdefault(k, []).append(z[k])
        arr = {k: np.concatenate(v) for k, v in arrays.items()}
        if len({r["ordinal"] for r in periods}) != len(periods):
            raise SystemExit(f"{split}: a period appears in two shards")
        if study:
            from tma2.timelate.study import study_split
            from tma2.timelate.study3 import study_split3

            if controls:
                from tma2.timelate.study4 import study_split4

                any_learned = any_learned or learned_here
                if learned_here:
                    _require_controls_record(a.controls_record, digest)
                if shifted:
                    from tma2.timelate.study5 import study_split5

                    r2 = study_split5(arr, periods, plan)
                elif adaptive:
                    from tma2.timelate.study6 import study_split6

                    r2 = study_split6(arr, periods, plan)
                elif laddered:
                    from tma2.timelate.study7 import study_split7

                    r2 = study_split7(arr, periods, plan)
                else:
                    r2 = study_split4(arr, periods, plan)
            else:
                r2 = (study_split3 if repair else study_split)(arr, periods, plan)
            for key in ("dataset_digest", "seed", "search_code_sha256", "git_commit"):
                r2[key] = sorted({h[key] for h in headers})
            r2["git_dirty"] = any(h["git_dirty"] for h in headers)
            r2["condition"] = sorted({str(h.get("condition")) for h in headers})
            r2["thinning"] = sorted({str(h.get("thinning")) for h in headers})
            reading[split] = r2
            payload2: dict[str, Any] = dict(arr)
            np.savez_compressed(out / f"{split}.errors.npz", **payload2)
            (out / f"{split}.periods.json").write_text(json.dumps(periods) + "\n")
            continue
        period, bound = arr["period"], arr["bound"].astype(np.float64)
        det = np.isfinite(bound[:, 0]) & (bound[:, 0] < UNDETERMINED)
        systems: dict[str, Any] = {}
        meds: dict[str, np.ndarray] = {}
        for k in sorted(arr):
            if not k.startswith("err_"):
                continue
            name, e = k[4:], arr[k].astype(np.float64)
            _ids, m = period_medians(e, period, bound)
            meds[name] = m
            rec: dict[str, Any] = {
                "median_period_range": float(np.median(m)) if m.size else float("nan"),
                "periods_over_10pct": float(np.mean(m > 0.1)) if m.size else float("nan"),
                "rows_without_state": int((det & ~np.isfinite(e[:, 0])).sum()),
            }
            for c, col in enumerate(COLS[:3]):
                ok = det & np.isfinite(e[:, c]) & np.isfinite(bound[:, c]) & (bound[:, c] > 0)
                rec[f"median_rows_{col}"] = float(np.median(e[ok, c])) if ok.any() else float("nan")
                rec[f"efficiency_{col.split('_')[0]}"] = (
                    float(np.median(e[ok, c] / bound[ok, c]) / Q) if ok.any() else float("nan")
                )
            tight = float((plan.get("reference") or {}).get("tight_bound", 0.05))
            bands = {
                "tight": det & (bound[:, 0] < tight),
                "middle": det & (bound[:, 0] >= tight) & (bound[:, 0] < 0.2),
                "loose": det & (bound[:, 0] >= 0.2),
            }
            for label, k in bands.items():
                ok = k & np.isfinite(e[:, 0])
                rec[f"efficiency_range_{label}"] = (
                    float(np.median(e[ok, 0] / bound[ok, 0]) / Q) if ok.any() else float("nan")
                )
                rec[f"median_rows_range_{label}"] = (
                    float(np.median(e[ok, 0])) if ok.any() else float("nan")
                )
            rec["rows_by_band"] = {label: int(k.sum()) for label, k in bands.items()}
            systems[name] = rec
        ratios = {
            "c2_over_search": ratio(meds["c2"], meds["search"]),
            "c2_over_search_none": ratio(meds["c2"], meds["search-none"]),
            "search_over_truth": ratio(meds["search"], meds["truth-map"]),
        }
        if "history-map" in meds:
            ratios["search_over_history"] = ratio(meds["search"], meds["history-map"])
        reading[split] = {
            "periods": len(periods),
            "periods_with_determined_rows": int(meds["c2"].size),
            "scored_rows": int(period.size),
            "determined_rows": int(det.sum()),
            "dataset_digest": sorted({h["dataset_digest"] for h in headers}),
            "seed": sorted({h["seed"] for h in headers}),
            "search_code_sha256": sorted({h["search_code_sha256"] for h in headers}),
            "git_commit": sorted({h["git_commit"] for h in headers}),
            "git_dirty": any(h["git_dirty"] for h in headers),
            "systems": systems,
            "ratios": ratios,
            "candidates": candidate_reading(periods, float(plan["temperature"]), int(plan["top"])),
        }
        payload: dict[str, Any] = dict(arr)
        np.savez_compressed(out / f"{split}.errors.npz", **payload)
        (out / f"{split}.periods.json").write_text(json.dumps(periods) + "\n")
    extra_summary: dict[str, Any] = {}
    if repair:
        from tma2.timelate.study3 import soundness3

        if controls:
            from tma2.timelate.study4 import soundness4

            sound = soundness4(reading, plan) if "man2" in reading else None
            if adaptive and "criteria6" in plan:
                from tma2.timelate.study6 import criteria6

                extra_summary["criteria"] = criteria6(reading, plan)
            if "criteria" in plan and any(
                f"{k}-arc" in r["systems"]
                for r in reading.values()
                for k in plan["criteria"]["learned"]
            ):
                from tma2.timelate.study4 import criteria4

                extra_summary["criteria"] = criteria4(reading, plan)
        else:
            sound = soundness3(reading, plan) if "man2" in reading else None
        extra_summary["learned_scored"] = any_learned
        summary3 = {
            **extra_summary,
            "plan": a.plan,
            "plan_sha256": digest,
            "scorer_git_commit": g.commit,
            "scorer_git_dirty": g.dirty,
            "study": plan["study"],
            "soundness": sound,
            "splits": reading,
        }
        (out / "summary.json").write_text(json.dumps(summary3, indent=1) + "\n")
        print("soundness", json.dumps(sound))
        for split, r in reading.items():
            print(f"{split}: {r['periods']} periods, {r['periods_scored']} scored")
        return 3 if a.gate and sound is not None and not sound["pass"] else 0
    if study:
        return _study_report(a, plan, digest, g, reading, out)
    if "man2" not in reading:
        raise SystemExit("no man2 shards")
    checks = verdicts(reading, plan["criteria"])
    summary = {
        "plan": a.plan,
        "plan_sha256": digest,
        "scorer_git_commit": g.commit,
        "scorer_git_dirty": g.dirty,
        "criteria": plan["criteria"],
        "checks": checks,
        "splits": reading,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for split, r in reading.items():
        print(f"{split}: {r['periods']} periods, {r['periods_with_determined_rows']} scored")
        for name, s in r["systems"].items():
            print(
                f"  {name:12s} median {s['median_period_range']:.4f}  over 10% "
                f"{s['periods_over_10pct']:.2f}  eff {s['efficiency_range']:.2f} "
                f"{s['efficiency_course']:.2f} {s['efficiency_speed']:.2f}"
            )
        for name, v in r["ratios"].items():
            print(f"  {name}: {v['value']:.2f} [{v['lo']:.2f}, {v['hi']:.2f}]")
        c = r["candidates"]
        print(f"  candidates: {json.dumps({k: v for k, v in c.items() if k != 'bins'})}")
    failed = [k for k, v in checks.items() if v.get("pass") is False]
    for k, v in checks.items():
        print(k, json.dumps(v))
    return 3 if a.gate and failed else 0


def _repairs(a: argparse.Namespace, plan: dict[str, Any], digest: str, g: Any, out: Path) -> int:
    """Spec 042 (runner run16, developed as run11): per split, ``ctl`` against each of prior
    version 4's repairs (``study11``); where the plan registers a rule, its output."""
    import numpy as np

    from tma2.timelate.study11 import study_split11

    reading: dict[str, Any] = {}
    for split in plan["splits"]:
        files = sorted(
            Path(a.shards).glob(f"{split}.*.json"), key=lambda p: int(p.name.split(".")[1])
        )
        if not files:
            continue
        recs: list[dict[str, Any]] = []
        headers = []
        arrays: dict[str, list[Any]] = {}
        for f in files:
            j = json.loads(f.read_text())
            if j["header"]["plan_sha256"] != digest:
                raise SystemExit(f"{f}: made with another plan ({j['header']['plan_sha256'][:8]})")
            headers.append(j["header"])
            recs += j["periods"]
            z = np.load(f.with_suffix(".npz"))
            for k in z.files:
                arrays.setdefault(k, []).append(z[k])
        if len({r["ordinal"] for r in recs}) != len(recs):
            raise SystemExit(f"{split}: a period appears in two shards")
        arr = {k: np.concatenate(v) for k, v in arrays.items()}
        r = study_split11(arr, recs)
        for key in ("dataset_digest", "seed", "search_code_sha256", "git_commit"):
            r[key] = sorted({h[key] for h in headers})
        r["git_dirty"] = any(h["git_dirty"] for h in headers)
        r["condition"] = sorted({str(h.get("condition")) for h in headers})
        reading[split] = r
        kept: dict[str, Any] = dict(arr)
        np.savez_compressed(out / f"{split}.errors.npz", **kept)
        (out / f"{split}.periods.json").write_text(json.dumps(recs) + "\n")
    rule = None
    if plan.get("rule"):
        from tma2.timelate.study11 import rule_output

        rule = rule_output(reading, plan["rule"])
    summary = {
        "plan": a.plan,
        "plan_sha256": digest,
        "scorer_git_commit": g.commit,
        "scorer_git_dirty": g.dirty,
        "rule": rule,
        "splits": reading,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    nan = float("nan")
    for split, r in reading.items():
        print(f"{split}: {r['periods']} periods")
        for s, row in r["systems"].items():
            rr = (row.get("ctl_over_system") or {}).get("range", {})
            print(
                f"  {s}: ctl/system range {rr.get('geometric_mean', nan):.3f} "
                f"[{rr.get('lo', nan):.3f}, {rr.get('hi', nan):.3f}] "
                f"false {row['false_on_quiet']['rate']:.3f} "
                f"one-quiet {row['one_called_quiet']['rate']:.3f} "
                f"first-right {row['first_right']['rate']:.3f}"
            )
    if rule is not None:
        print("rule:", json.dumps(rule))
    return 0


def _advice(a: argparse.Namespace, plan: dict[str, Any], digest: str, g: Any, out: Path) -> int:
    """Spec 047 (runner run15, development): per split, the shards' period records merged and a
    first look (``study15``): each policy's range error at the leg's end against the advice's."""
    from tma2.timelate.study15 import read_split15

    reading: dict[str, Any] = {}
    for split in plan["splits"]:
        files = sorted(
            Path(a.shards).glob(f"{split}.*.json"), key=lambda p: int(p.name.split(".")[1])
        )
        if not files:
            continue
        recs: list[dict[str, Any]] = []
        headers = []
        for f in files:
            j = json.loads(f.read_text())
            if j["header"]["plan_sha256"] != digest:
                raise SystemExit(f"{f}: made with another plan ({j['header']['plan_sha256'][:8]})")
            headers.append(j["header"])
            recs += j["periods"]
        if len({r["ordinal"] for r in recs}) != len(recs):
            raise SystemExit(f"{split}: a period appears in two shards")
        r = read_split15(recs)
        for key in ("dataset_digest", "seed", "search_code_sha256", "git_commit"):
            r[key] = sorted({h[key] for h in headers})
        r["git_dirty"] = any(h["git_dirty"] for h in headers)
        r["condition"] = sorted({str(h.get("condition")) for h in headers})
        reading[split] = r
        (out / f"{split}.periods.json").write_text(json.dumps(recs) + "\n")
    summary = {
        "plan": a.plan,
        "plan_sha256": digest,
        "scorer_git_commit": g.commit,
        "scorer_git_dirty": g.dirty,
        "splits": reading,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for split, r in reading.items():
        print(split, json.dumps(r["ratios"]))
    return 0


def _statement(a: argparse.Namespace, plan: dict[str, Any], digest: str, g: Any, out: Path) -> int:
    """Spec 046 (runner run14): per split, the shards merged (arrays and period records, read
    offline by ``study14``) and a first look: the raw Laplace interval's coverage."""
    import numpy as np

    from tma2.timelate.study14 import raw_look, rule14, study_split14

    frozen = None
    if plan.get("statement"):  # spec 046's registered statement, bound by digest
        from tma2.segment.gate import sha256_file as _sha

        if _sha(plan["statement"]) != plan["statement_sha256"]:
            raise SystemExit(f"{plan['statement']}: digest differs from the plan's")
        frozen = json.loads(Path(plan["statement"]).read_text())

    reading: dict[str, Any] = {}
    for split in plan["splits"]:
        files = sorted(
            Path(a.shards).glob(f"{split}.*.json"), key=lambda p: int(p.name.split(".")[1])
        )
        if not files:
            continue
        recs: list[dict[str, Any]] = []
        headers = []
        arrays: dict[str, list[Any]] = {}
        for f in files:
            j = json.loads(f.read_text())
            if j["header"]["plan_sha256"] != digest:
                raise SystemExit(f"{f}: made with another plan ({j['header']['plan_sha256'][:8]})")
            headers.append(j["header"])
            recs += j["periods"]
            z = np.load(f.with_suffix(".npz"))
            for k in z.files:
                arrays.setdefault(k, []).append(z[k])
        if len({r["ordinal"] for r in recs}) != len(recs):
            raise SystemExit(f"{split}: a period appears in two shards")
        arr = {k: np.concatenate(v) for k, v in arrays.items()}
        r = raw_look(arr, recs)
        if frozen is not None:
            r["statement"] = study_split14(arr, recs, frozen)
        for key in ("dataset_digest", "seed", "search_code_sha256", "git_commit"):
            r[key] = sorted({h[key] for h in headers})
        r["git_dirty"] = any(h["git_dirty"] for h in headers)
        r["condition"] = sorted({str(h.get("condition")) for h in headers})
        reading[split] = r
        kept: dict[str, Any] = dict(arr)
        np.savez_compressed(out / f"{split}.errors.npz", **kept)
        (out / f"{split}.periods.json").write_text(json.dumps(recs) + "\n")
    summary = {
        "plan": a.plan,
        "plan_sha256": digest,
        "scorer_git_commit": g.commit,
        "scorer_git_dirty": g.dirty,
        "splits": reading,
    }
    if frozen is not None and plan.get("rule") and plan["rule"]["split"] in reading:
        summary["rule"] = rule14({k: v["statement"] for k, v in reading.items()}, plan["rule"])
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for split, r in reading.items():
        print(f"{split}: {r['periods']} periods, raw 90% coverage", r["raw_coverage"])
        st = r.get("statement")
        if st:
            for q, v in st["intervals"].items():
                lo, hi = v["coverage_ci"]
                print(f"  {q}: coverage {v['coverage']:.3f} [{lo:.3f}, {hi:.3f}]")
            print(
                f"  history: observed - stated {st['history'].get('difference', float('nan')):+.3f}"
            )
    if "rule" in summary:
        print("rule:", json.dumps(summary["rule"]))
    return 0


def _joined(a: argparse.Namespace, plan: dict[str, Any], digest: str, g: Any, out: Path) -> int:
    """Spec 025 (runner run8): per split, paired per-period ratios and the readings of
    ``study8``; the verdict by the registered rule where the plan names one."""
    import numpy as np

    from tma2.timelate.study8 import soundness, study_split8, verdict
    from tma2.timelate.study9 import study_split9, verdict9
    from tma2.timelate.study10 import study_split10

    cprior = plan.get("runner") == "run10"
    carry = plan.get("runner") == "run9" or cprior

    reading: dict[str, Any] = {}
    for split in plan["splits"]:
        files = sorted(
            Path(a.shards).glob(f"{split}.*.json"), key=lambda p: int(p.name.split(".")[1])
        )
        if not files:
            continue
        recs: list[dict[str, Any]] = []
        headers = []
        arrays: dict[str, list[Any]] = {}
        for f in files:
            j = json.loads(f.read_text())
            if j["header"]["plan_sha256"] != digest:
                raise SystemExit(f"{f}: made with another plan ({j['header']['plan_sha256'][:8]})")
            headers.append(j["header"])
            recs += j["periods"]
            z = np.load(f.with_suffix(".npz"))
            for k in z.files:
                arrays.setdefault(k, []).append(z[k])
        if len({r["ordinal"] for r in recs}) != len(recs):
            raise SystemExit(f"{split}: an engagement appears in two shards")
        arr = {k: np.concatenate(v) for k, v in arrays.items()}
        if cprior:
            r = study_split10(arr, recs)
        else:
            r = study_split9(arr, recs) if carry else study_split8(arr, recs)
        r["verdict"] = verdict(r)
        if carry:
            r["verdict_carry"] = verdict9(r)
        if split == "man2":
            sd = plan.get("soundness") or {}
            r["soundness"] = soundness(
                r,
                arr,
                recs,
                tight=float(sd.get("tight_bound", 0.05)),
                band=(float(sd.get("band", [0.8, 1.3])[0]), float(sd.get("band", [0.8, 1.3])[1])),
                converged_min=float(sd.get("answered_min", 0.95)),
                statistic=str(sd.get("statistic", "pooled")),
                min_rows=int(sd.get("min_rows", 10)),
            )
        for key in ("dataset_digest", "seed", "search_code_sha256", "git_commit"):
            r[key] = sorted({h[key] for h in headers})
        r["git_dirty"] = any(h["git_dirty"] for h in headers)
        r["condition"] = sorted({str(h.get("condition")) for h in headers})
        reading[split] = r
        payload: dict[str, Any] = dict(arr)
        np.savez_compressed(out / f"{split}.errors.npz", **payload)
        (out / f"{split}.periods.json").write_text(json.dumps(recs) + "\n")
    summary = {
        "plan": a.plan,
        "plan_sha256": digest,
        "scorer_git_commit": g.commit,
        "scorer_git_dirty": g.dirty,
        "soundness": (reading.get("man2") or {}).get("soundness"),
        "splits": reading,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("soundness", json.dumps(summary["soundness"]))
    for split, r in reading.items():
        aj = r["ratios"].get("alone/joint", {}).get("range", {})
        nan = float("nan")
        print(
            f"{split}: {r['periods_scored']} periods; "
            f"alone/joint {aj.get('value', nan):.2f} "
            f"[{aj.get('lo', nan):.2f}, {aj.get('hi', nan):.2f}] "
            f"-> {r['verdict']['outcome']}"
        )
        if "carry" in r:
            for c in ("carry/joint", "alone/carry"):
                d = r["carry"]["ratios"][c]["range"]
                print(
                    f"  {c} {d.get('value', nan):.2f} "
                    f"[{d.get('lo', nan):.2f}, {d.get('hi', nan):.2f}]"
                )
            print(f"  -> {r['verdict_carry']}")
        if "cprior" in r:
            for c in ("cprior/joint", "alone/cprior", "carry/cprior"):
                d = r["cprior"]["ratios"][c]["range"]
                print(
                    f"  {c} {d.get('value', nan):.3f} "
                    f"[{d.get('lo', nan):.3f}, {d.get('hi', nan):.3f}]"
                )
    sound = summary["soundness"]
    return 3 if a.gate and sound is not None and not sound["pass"] else 0


def _require_controls_record(path: str | None, plan_digest: str) -> None:
    """Spec 016 FR-014: a learned track is scored only when the classical controls'
    validation record exists, is committed, was made with this plan and passed its
    soundness check."""
    import subprocess

    if not path:
        raise SystemExit("learned tracks present: --controls-record is required (FR-014)")
    f = Path(path) / "summary.json"
    if not f.exists():
        raise SystemExit(f"{f}: no controls' validation record")
    rec = json.loads(f.read_text())
    if rec.get("plan_sha256") != plan_digest:
        raise SystemExit(f"{f}: made with another plan")
    if not (rec.get("soundness") or {}).get("pass"):
        raise SystemExit(f"{f}: the controls' validation did not pass its soundness check")
    if rec.get("learned_scored"):
        raise SystemExit(f"{f}: a learned track was scored in the controls' validation")
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", str(f)], capture_output=True, check=False
    )
    clean = subprocess.run(
        ["git", "status", "--porcelain", "--", str(f)], capture_output=True, text=True, check=False
    )
    if tracked.returncode != 0 or clean.stdout.strip():
        raise SystemExit(f"{f}: the controls' validation record is not committed")


def _study_report(
    a: argparse.Namespace,
    plan: dict[str, Any],
    digest: str,
    g: Any,
    reading: dict[str, Any],
    out: Path,
) -> int:
    """Spec 014: a registered study, not a gate. Exit 3 only when ``--gate`` is given (a
    validation run) and the soundness stop fails."""
    from tma2.timelate.study import soundness

    sound = soundness(reading, plan) if "man2" in reading else None
    summary = {
        "plan": a.plan,
        "plan_sha256": digest,
        "scorer_git_commit": g.commit,
        "scorer_git_dirty": g.dirty,
        "study": plan["study"],
        "soundness": sound,
        "splits": reading,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for split, r in reading.items():
        print(f"{split}: {r['periods']} periods, {r['periods_with_determined_rows']} scored")
        for name, s in r["systems"].items():
            print(
                f"  {name:14s} median {s.get('median_period_range', float('nan')):.4f}  "
                f"eff {s['efficiency_range']:.2f} {s['efficiency_course']:.2f} "
                f"{s['efficiency_speed']:.2f}  tight {s['efficiency_range_tight']:.2f}"
            )
        for name, v in r["comparisons"].items():
            m, p = v["of_medians"], v["paired"]
            print(
                f"  {name}: of medians {m['value']:.2f} [{m['lo']:.2f}, {m['hi']:.2f}]  paired "
                f"{p['geometric_mean']:.2f} [{p['lo']:.2f}, {p['hi']:.2f}]  a better "
                f"{p['a_better']:.2f}"
            )
        for key in ("classes", "classes_among_wrong", "gain_share", "headroom", "quiet"):
            if key in r:
                print(f"  {key}: {json.dumps(r[key])}")
        for name, c in r["counts"].items():
            print(f"  counts {name}: {json.dumps(c['120'])}")
        print(f"  seconds per period: {json.dumps(r['seconds_per_period'])}")
    print("soundness", json.dumps(sound))
    return 3 if a.gate and sound is not None and not sound["pass"] else 0


if __name__ == "__main__":
    raise SystemExit(main())


def _load_split(
    shards: str, split: str, digest: str
) -> tuple[Any, list[dict[str, Any]], list[Any]]:
    import numpy as np

    files = sorted(Path(shards).glob(f"{split}.*.json"), key=lambda p: int(p.name.split(".")[1]))
    recs: list[dict[str, Any]] = []
    headers = []
    arrays: dict[str, list[Any]] = {}
    for f in files:
        j = json.loads(f.read_text())
        if j["header"]["plan_sha256"] != digest:
            raise SystemExit(f"{f}: made with another plan ({j['header']['plan_sha256'][:8]})")
        headers.append(j["header"])
        recs += j["periods"]
        z = np.load(f.with_suffix(".npz"))
        for k in z.files:
            arrays.setdefault(k, []).append(z[k])
    if len({r["ordinal"] for r in recs}) != len(recs):
        raise SystemExit(f"{split}: a period appears in two shards")
    arr = {k: np.concatenate(v) for k, v in arrays.items()}
    return arr, recs, headers


def _robust(a: argparse.Namespace, plan: dict[str, Any], digest: str, g: Any, out: Path) -> int:
    """Spec 045 (runner run12): the tuning rule on this run's periods, then per split every
    error model against ``ctl`` at the standing declaration and at each system's own (from
    ``--tuned``, else this run's own tuning, labelled so), and the choice of ``ctl-robust``."""
    import numpy as np

    from tma2.timelate.study12 import choose, study_split12, tune

    systems = list(plan["variants"])
    data = {}
    meta: dict[str, Any] = {}
    for split in plan["splits"]:
        arr, recs, headers = _load_split(a.shards, split, digest)
        if not recs:
            continue
        data[split] = (arr, recs)
        m: dict[str, Any] = {
            k: sorted({h[k] for h in headers})
            for k in ("dataset_digest", "seed", "search_code_sha256", "git_commit")
        }
        m["git_dirty"] = any(h["git_dirty"] for h in headers)
        m["condition"] = sorted({str(h.get("condition")) for h in headers})
        meta[split] = m
        kept: dict[str, Any] = dict(arr)
        np.savez_compressed(out / f"{split}.errors.npz", **kept)
        (out / f"{split}.periods.json").write_text(json.dumps(recs) + "\n")
    own_tuning = tune(data, systems)
    tuned_from: Any
    if a.tuned:
        source = json.loads(Path(a.tuned).read_text())
        tuned = source["tuning"]["chosen"]
        tuned_from = {"file": a.tuned, "seed": source.get("seeds")}
    else:
        tuned, tuned_from = own_tuning["chosen"], "this run (label only)"
    reading = {}
    for split, (arr, recs) in data.items():
        r = study_split12(arr, recs, systems, tuned)
        r.update(meta[split])
        reading[split] = r
    summary = {
        "plan": a.plan,
        "plan_sha256": digest,
        "scorer_git_commit": g.commit,
        "scorer_git_dirty": g.dirty,
        "seeds": sorted({s for m in meta.values() for s in m["seed"]}),
        "tuning": own_tuning,
        "tuned_from": tuned_from,
        "choice": choose(reading, systems),
        "splits": reading,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    nan = float("nan")
    print("tuning:", json.dumps(own_tuning["chosen"]))
    for split, rd in reading.items():
        print(f"{split}: {rd['periods']} periods")
        for s, row in rd["systems"].items():
            for which in ("standing", "own"):
                r = row.get(which)
                if r is None:
                    continue
                rr = (r.get("ctl_over_system") or {}).get("range", {})
                print(
                    f"  {s} {which}: ctl/system range {rr.get('geometric_mean', nan):.3f} "
                    f"[{rr.get('lo', nan):.3f}, {rr.get('hi', nan):.3f}] "
                    f"false {r['false_on_quiet']['rate']:.3f} "
                    f"one-quiet {r['one_called_quiet']['rate']:.3f}"
                )
    print("choice:", json.dumps(summary["choice"]["chosen"]))
    return 0
