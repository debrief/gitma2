"""The registration linter: checks a study's `registration.json` before its decision record binds.

Almost every record since Gate T was narrowed by its review panel for the same few faults: a tail
statistic read as typical, a harm clause that passed a real cost, constructed ties counted as
results, a pooled ratio hiding a split by the bound, a rule that could not fire, a line inside the
planned interval's noise, a forecast copied from the same day's development run. Each is listed in
AGENTS.md's gotchas, which no tool reads. This linter makes them checks.

A registration is a small JSON file next to the decision record (template:
`.specify/templates/registration.json`; fields in `site/docs/process/registration.md`). It does not
replace the plan: it declares, in a fixed form, what the plan's prose promises.

Each finding names the rule and the spec whose panel found the fault. Errors fail; warnings are
printed and must be answered in the decision record's README.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tma2.process.seeds import REGISTRY, Problem

UNITS = frozenset({"engagement", "period", "scenario", "chain", "window"})
RULE_KINDS = frozenset({"gain", "harm", "cost", "noninferior", "none"})
REQUIRES = frozenset({"lower_above", "upper_below"})
#: What every paired-ratio estimand reports beside its headline (Gate T, specs 016, 017, 019).
RATIO_REPORTS_REQUIRED = (
    "median_unit_ratio",
    "share_better",
    "share_2x_better",
    "share_2x_worse",
    "unit_count",
)
ONE_SIDED_TRIMS = frozenset({"trim_best", "trim_worst"})
Z95 = 1.959964


def _p(rule: str, where: str, message: str, error: bool = True) -> Problem:
    return Problem(where, f"[{rule}] {message}", error)


def _check_seeds(reg: dict[str, Any], seeds_registry: dict[str, Any] | None) -> list[Problem]:
    out: list[Problem] = []
    seeds = reg.get("seeds")
    spec = reg.get("spec")
    if not isinstance(seeds, dict) or not seeds:
        return [_p("L1", "seeds", "declare the seeds by role, e.g. {'test': 378}")]
    values = [v for v in seeds.values() if isinstance(v, int)]
    if len(values) != len(set(values)):
        out.append(_p("L1", "seeds", "one seed serves two roles"))
    if seeds_registry is None:
        return out
    by_seed = {int(e["seed"]): e for e in seeds_registry.get("seeds", [])}
    for role, seed in seeds.items():
        where = f"seeds.{role}"
        entry = by_seed.get(seed) if isinstance(seed, int) else None
        if entry is None:
            out.append(_p("L1", where, f"seed {seed} is not claimed in {REGISTRY}"))
            continue
        uses = entry["uses"]
        mine = [u for u in uses if u.get("spec") == spec]
        if role == "development":
            if not mine:
                out.append(_p("L1", where, f"record reuse of {seed} (tma2-seeds reuse)"))
            continue
        claim = uses[0]
        if claim.get("spec") != spec or claim.get("role") != role:
            out.append(
                _p(
                    "L1",
                    where,
                    f"seed {seed} was first claimed by spec {claim.get('spec')} as "
                    f"{claim.get('role')}: a {role} seed must be this spec's fresh claim",
                )
            )
    return out


def _check_estimand(
    est: dict[str, Any], i: int, reg: dict[str, Any], systems: set[str]
) -> list[Problem]:
    out: list[Problem] = []
    name = str(est.get("name", f"#{i}"))
    where = f"estimands.{name}"
    stat = est.get("statistic")
    reports = set(est.get("reports", []))

    for system in est.get("of", []):
        if system not in systems:
            out.append(_p("L10", where, f"'{system}' is not in systems (spec 039, 041)"))

    if stat == "ratio":
        missing = [r for r in RATIO_REPORTS_REQUIRED if r not in reports]
        if missing:
            out.append(
                _p(
                    "L3",
                    where,
                    f"a ratio must report {missing} beside it: a geometric mean or ratio of "
                    "medians can be a tail (Gate T, spec 016, spec 019)",
                )
            )
        if "bound_thirds" not in reports and not est.get("bound_thirds_na"):
            out.append(
                _p(
                    "L5",
                    where,
                    "read it by thirds of the bound, or say why not in bound_thirds_na: a "
                    "pooled 'level' can be a win and a loss cancelling (spec 039)",
                    error=False,
                )
            )
    if stat == "share" and "ratio_of_medians" not in reports:
        out.append(
            _p(
                "L3",
                where,
                "a share of a log gap is a tail statistic: report ratio_of_medians and "
                "trim_both beside it (spec 038)",
                error=False,
            )
        )
    one_sided = sorted(reports & ONE_SIDED_TRIMS)
    if one_sided:
        out.append(
            _p(
                "L4",
                where,
                f"{one_sided}: trimming one end reads spread as a tail; trim both (spec 019)",
            )
        )

    if reg.get("chained") and est.get("constructed_ties") != "excluded":
        out.append(
            _p(
                "L9",
                where,
                "a chained system equals its control by construction on some units: set "
                "constructed_ties to 'excluded' (spec 026, 028)",
            )
        )

    if est.get("thresholds") and not est.get("sensitivities"):
        out.append(
            _p(
                "L13",
                where,
                "a statistic that depends on a threshold or match tolerance is reported at "
                "every registered sensitivity value (specs 014, 015, 017)",
                error=False,
            )
        )

    rule = est.get("rule")
    if not isinstance(rule, dict):
        out.append(_p("L6", where, "declare a rule, or {'kind': 'none'} for a reading only"))
        return out
    kind = rule.get("kind")
    if kind not in RULE_KINDS:
        out.append(_p("L6", where, f"rule kind must be one of {sorted(RULE_KINDS)}"))
        return out
    if kind == "none":
        return out
    line = rule.get("line")
    require = rule.get("require")
    if not isinstance(line, (int, float)) or line <= 0:
        out.append(_p("L6", where, "a rule needs a positive ratio line"))
        return out
    higher_is = est.get("higher_is")
    if higher_is not in ("better", "worse"):
        out.append(_p("L6", where, "say which way the ratio reads: higher_is 'better' or 'worse'"))
    if require not in REQUIRES:
        out.append(
            _p("L6", where, f"rule.require must be one of {sorted(REQUIRES)}: say which limit")
        )
    elif higher_is in ("better", "worse"):
        # The side of the line where the candidate is better.
        good = "lower_above" if higher_is == "better" else "upper_below"
        bad = "upper_below" if higher_is == "better" else "lower_above"
        if kind in ("cost", "noninferior") and require != good:
            out.append(
                _p(
                    "L6",
                    where,
                    f"a cost you mean to bound passes only when the whole interval is on the "
                    f"acceptable side ({good}); 'not wholly beyond the line' passes any cost up "
                    "to the line plus the half-width (spec 041)",
                )
            )
        elif kind == "gain" and require != good:
            out.append(_p("L6", where, f"a gain is declared with the interval {good} the line"))
        elif kind == "harm":
            if require != bad:
                out.append(_p("L6", where, f"harm is declared with the interval {bad} the line"))
            out.append(
                _p(
                    "L6",
                    where,
                    "a harm clause declares only the harm it can prove, so it bounds no cost; "
                    "add a 'cost' clause if a cost must be shown small (spec 041)",
                    error=False,
                )
            )

    out += _check_power(est, where, float(line))
    return out


def _check_power(est: dict[str, Any], where: str, line: float) -> list[Problem]:
    out: list[Problem] = []
    tuning = est.get("tuning")
    planned = est.get("planned_units")
    if not isinstance(tuning, dict):
        return [
            _p(
                "L7",
                where,
                "give the tuning reading (point, sd_log_unit, n_units, fires): a rule is not "
                "registered before it is seen to be decidable (specs 015, 017, 037)",
            )
        ]
    if tuning.get("fires") is not True:
        out.append(
            _p(
                "L8",
                where,
                "check on tuning data that each clause of the rule can fire, and set fires: "
                "true (specs 017, 028)",
            )
        )
    sd = tuning.get("sd_log_unit")
    point = tuning.get("point")
    if not isinstance(sd, (int, float)) or sd <= 0 or not isinstance(planned, int) or planned < 2:
        out.append(_p("L7", where, "need tuning.sd_log_unit (> 0) and planned_units (an integer)"))
        return out
    half = Z95 * float(sd) / math.sqrt(planned)
    detectable = math.exp(2.8 * float(sd) / math.sqrt(planned))
    if isinstance(point, (int, float)) and point > 0:
        gap = abs(math.log(float(point)) - math.log(line))
        if gap < half:
            out.append(
                _p(
                    "L7",
                    where,
                    f"the tuning point {point} is within the planned 95% half-width of the line "
                    f"{line} (log half-width {half:.3f}, detectable ratio about "
                    f"{detectable:.3f} at 80% power with {planned} units): the outcome is a "
                    "coin's toss at this size; enlarge the test or do not register the line "
                    "(specs 015, 037)",
                    error=False,
                )
            )
    return out


def _check_soundness(reg: dict[str, Any]) -> list[Problem]:
    out: list[Problem] = []
    for i, s in enumerate(reg.get("soundness", [])):
        where = f"soundness.{s.get('name', i)}"
        if not isinstance(s.get("expected_under_own_model"), (int, float)):
            out.append(
                _p(
                    "L11",
                    where,
                    "give the statistic's value for a perfect reference under its own model "
                    "(a geometric mean of |z|/0.6745 is 0.79, not 1; spec 025)",
                )
            )
        if s.get("fault_tested") is not True:
            out.append(
                _p(
                    "L11",
                    where,
                    "test the check against the fault it exists to catch before registering "
                    "it (T-a would have passed the truth-started fit; Gate T)",
                )
            )
        if s.get("unit") == "row":
            out.append(
                _p(
                    "L2",
                    where,
                    "a fit's rows share one error: a statistic pooled over rows has the power "
                    "of the number of engagements (spec 025)",
                )
            )
    return out


def _check_forecasts(reg: dict[str, Any]) -> list[Problem]:
    out: list[Problem] = []
    for i, f in enumerate(reg.get("forecasts", [])):
        where = f"forecasts.{f.get('estimand', i)}"
        written, source = f.get("written"), f.get("source_run_date")
        if not written or not source:
            out.append(_p("L12", where, "give written and source_run_date", error=False))
        elif written == source:
            out.append(
                _p(
                    "L12",
                    where,
                    "written the day of the run it comes from: a restatement, not a "
                    "prediction (specs 015, 039); label it so",
                    error=False,
                )
            )
    return out


def lint(reg: dict[str, Any], seeds_registry: dict[str, Any] | None = None) -> list[Problem]:
    """All findings for one registration."""
    out: list[Problem] = []
    spec = reg.get("spec")
    if not isinstance(spec, str) or len(spec) != 3 or not spec.isdigit():
        out.append(_p("L0", "spec", "spec must be a three-digit string"))
    if not reg.get("plan"):
        out.append(_p("L0", "plan", "name the plan this registration describes"))
    out += _check_seeds(reg, seeds_registry)
    unit = reg.get("unit")
    if unit not in UNITS:
        out.append(
            _p(
                "L2",
                "unit",
                f"the bootstrap unit must be one of {sorted(UNITS)}; never rows, and two "
                "contacts sharing an ownship are one engagement (specs 025, 028)",
            )
        )
    systems = set(reg.get("systems", []))
    if not systems:
        out.append(_p("L10", "systems", "list every system the run scores (spec 039, 041)"))
    if "reported_beside" not in reg:
        out.append(
            _p(
                "L10",
                "reported_beside",
                "list the comparisons reported beside the rule (the told-truth solve, "
                "controls); an empty list says there are none (Gate H, spec 037)",
                error=False,
            )
        )
    estimands = reg.get("estimands")
    if not isinstance(estimands, list) or not estimands:
        out.append(_p("L0", "estimands", "declare at least one estimand"))
    else:
        for i, est in enumerate(estimands):
            out += _check_estimand(est, i, reg, systems)
    out += _check_soundness(reg)
    out += _check_forecasts(reg)
    return out


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tma2-reglint", description=__doc__.splitlines()[0])
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="registration.json files or folders holding one; default: every "
        "experiments/*/registration.json",
    )
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    args = parser.parse_args(argv)
    root: Path = args.root
    paths: list[Path] = args.paths or sorted(root.glob("experiments/*/registration.json"))
    seeds_path = root / REGISTRY
    seeds_registry = json.loads(seeds_path.read_text()) if seeds_path.exists() else None
    failed = False
    for path in paths:
        if path.is_dir():
            path = path / "registration.json"
        problems = lint(json.loads(path.read_text()), seeds_registry)
        for problem in problems:
            print(f"{path}: {problem}", file=sys.stderr)
        errors = sum(p.error for p in problems)
        warnings = len(problems) - errors
        print(f"{path}: {errors} error(s), {warnings} warning(s)")
        failed |= errors > 0 or (args.strict and warnings > 0)
    if not paths:
        print("no registrations found")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
