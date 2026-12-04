"""The seed registry (`configs/seeds.json`) and its checks.

Seeds were claimed twice by parallel sessions (349-351 by specs 025 and 026; 362-363 by specs 029
and 030) because the only record of "the next fresh seed" was prose in AGENTS.md. The registry is
the single record: a fresh seed is claimed here, in a commit, before anything is generated from
it, and CI refuses a second claim on a seed without a recorded `conflict`.

`tma2-seeds check` runs in CI; `tma2-seeds claim --spec 042 --simulator man2 tuning validation
test` claims the next fresh seeds in order and rewrites the file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REGISTRY = Path("configs/seeds.json")

#: Roles that claim a seed. A seed's first use must be one of these.
CLAIM_ROLES = frozenset({"tuning", "validation", "test", "stream", "noise-free", "unused"})
#: Reuse of a spent seed for development work: never a fresh claim.
REUSE_ROLES = frozenset({"development"})
ROLES = CLAIM_ROLES | REUSE_ROLES
SIMULATORS = frozenset({"man2", "layout", "long", "real"})  # real: spec 049, AIS targets

_NEXT_FRESH_PROSE = re.compile(r"next fresh seed is (?:still )?(\d+)")


@dataclass(frozen=True)
class Problem:
    """One finding of a check. `error` fails CI; a warning does not."""

    where: str
    message: str
    error: bool = True

    def __str__(self) -> str:
        return f"{'error' if self.error else 'warning'}: {self.where}: {self.message}"


def load(path: Path = REGISTRY) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text())
    return data


def dumps(registry: dict[str, Any]) -> str:
    """The registry's canonical text: header keys, then one line per seed (diff-friendly)."""
    lines = ["{"]
    head = [k for k in registry if k != "seeds"]
    for key in head:
        lines.append(f"  {json.dumps(key)}: {json.dumps(registry[key])},")
    lines.append('  "seeds": [')
    entries = registry.get("seeds", [])
    for i, entry in enumerate(entries):
        comma = "," if i < len(entries) - 1 else ""
        lines.append(f"    {json.dumps(entry)}{comma}")
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def check_registry(registry: dict[str, Any]) -> list[Problem]:
    """Structural and claim checks on the registry alone."""
    problems: list[Problem] = []
    first = registry.get("first_registered")
    nxt = registry.get("next_fresh")
    if not isinstance(first, int) or not isinstance(nxt, int):
        return [Problem("header", "first_registered and next_fresh must be integers")]
    seen: list[int] = []
    for entry in registry.get("seeds", []):
        seed = entry.get("seed")
        where = f"seed {seed}"
        if not isinstance(seed, int):
            problems.append(Problem("seeds", f"entry without an integer seed: {entry!r}"))
            continue
        if seed < first:
            problems.append(Problem(where, f"below first_registered ({first})"))
        if seed >= nxt:
            problems.append(Problem(where, f"not below next_fresh ({nxt}): raise next_fresh"))
        if seen and seed <= seen[-1]:
            problems.append(Problem(where, "seeds must be listed once, in increasing order"))
        seen.append(seed)
        uses = entry.get("uses")
        if not isinstance(uses, list) or not uses:
            problems.append(Problem(where, "needs at least one use"))
            continue
        claim_specs: list[str] = []
        for j, use in enumerate(uses):
            role, sim, spec = use.get("role"), use.get("simulator"), use.get("spec")
            if not isinstance(spec, str) or not re.fullmatch(r"\d{3}", spec):
                problems.append(Problem(where, f"use {j}: spec must be a three-digit string"))
            if role not in ROLES:
                problems.append(Problem(where, f"use {j}: unknown role {role!r}"))
            if sim not in SIMULATORS:
                problems.append(Problem(where, f"use {j}: unknown simulator {sim!r}"))
            if j == 0 and role in REUSE_ROLES:
                problems.append(Problem(where, "first use is development: a seed is claimed first"))
            if role in CLAIM_ROLES and isinstance(spec, str):
                claim_specs.append(spec)
        if len(set(claim_specs)) > 1 and not entry.get("conflict"):
            specs = ", ".join(sorted(set(claim_specs)))
            problems.append(
                Problem(
                    where,
                    f"claimed by more than one spec ({specs}): a fresh seed is claimed once. "
                    "Reuse a spent seed as role 'development', or record a 'conflict' note",
                )
            )
    expected = set(range(first, nxt))
    missing = sorted(expected - set(seen))
    if missing:
        problems.append(
            Problem("seeds", f"gaps between first_registered and next_fresh: {missing}")
        )
    return problems


def _config_seeds(obj: Any) -> Iterator[int]:
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "seed" and isinstance(value, int) and not isinstance(value, bool):
                yield value
            else:
                yield from _config_seeds(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _config_seeds(value)


def check_configs(registry: dict[str, Any], root: Path) -> list[Problem]:
    """Every `"seed"` at or above first_registered in configs/**/*.json is registered."""
    first = int(registry["first_registered"])
    known = {int(e["seed"]) for e in registry.get("seeds", [])}
    problems: list[Problem] = []
    configs = root / "configs"
    for path in sorted(configs.rglob("*.json")):
        if path.resolve() == (root / REGISTRY).resolve():
            continue
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        for seed in sorted(set(_config_seeds(data))):
            if seed >= first and seed not in known:
                rel = path.relative_to(root)
                problems.append(Problem(str(rel), f"seed {seed} is not in {REGISTRY}"))
    return problems


def check_agents_prose(registry: dict[str, Any], root: Path) -> list[Problem]:
    """The last "next fresh seed is N" in AGENTS.md agrees with the registry."""
    path = root / "AGENTS.md"
    if not path.exists():
        return []
    found = _NEXT_FRESH_PROSE.findall(path.read_text())
    if not found:
        return []
    prose = int(found[-1])
    nxt = int(registry["next_fresh"])
    if prose != nxt:
        return [
            Problem(
                "AGENTS.md",
                f"last 'next fresh seed is {prose}' disagrees with next_fresh {nxt} in {REGISTRY}",
            )
        ]
    return []


def check_all(root: Path) -> list[Problem]:
    path = root / REGISTRY
    registry = load(path)
    problems = check_registry(registry)
    if path.read_text() != dumps(registry):
        problems.append(
            Problem(str(REGISTRY), "not in canonical form: run `tma2-seeds format`", error=False)
        )
    if not any(p.where == "header" for p in problems):
        problems += check_configs(registry, root)
        problems += check_agents_prose(registry, root)
    return problems


def claim(registry: dict[str, Any], spec: str, roles: Sequence[str], simulator: str) -> list[int]:
    """Append the next fresh seeds for `roles`, in order, and advance next_fresh."""
    if not re.fullmatch(r"\d{3}", spec):
        raise ValueError("spec must be a three-digit string, e.g. 042")
    if simulator not in SIMULATORS:
        raise ValueError(f"unknown simulator {simulator!r}")
    bad = [r for r in roles if r not in CLAIM_ROLES]
    if bad:
        raise ValueError(f"cannot claim a fresh seed for roles {bad}")
    start = int(registry["next_fresh"])
    seeds = list(range(start, start + len(roles)))
    for seed, role in zip(seeds, roles, strict=True):
        registry["seeds"].append(
            {"seed": seed, "uses": [{"spec": spec, "role": role, "simulator": simulator}]}
        )
    registry["next_fresh"] = start + len(roles)
    return seeds


def reuse(registry: dict[str, Any], seed: int, spec: str, simulator: str, note: str) -> None:
    """Record development reuse of a spent seed."""
    for entry in registry["seeds"]:
        if entry["seed"] == seed:
            use: dict[str, str] = {"spec": spec, "role": "development", "simulator": simulator}
            if note:
                use["note"] = note
            entry["uses"].append(use)
            return
    raise ValueError(f"seed {seed} was never claimed: claim it before reusing it")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tma2-seeds", description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path("."))
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="check the registry, configs and AGENTS.md (CI)")
    sub.add_parser("format", help="rewrite the registry in canonical form")
    sub.add_parser("next", help="print the next fresh seed")
    p_claim = sub.add_parser("claim", help="claim the next fresh seeds, one per role, in order")
    p_claim.add_argument("--spec", required=True)
    p_claim.add_argument("--simulator", required=True, choices=sorted(SIMULATORS))
    p_claim.add_argument("roles", nargs="+", choices=sorted(CLAIM_ROLES))
    p_reuse = sub.add_parser("reuse", help="record development reuse of a spent seed")
    p_reuse.add_argument("seed", type=int)
    p_reuse.add_argument("--spec", required=True)
    p_reuse.add_argument("--simulator", required=True, choices=sorted(SIMULATORS))
    p_reuse.add_argument("--note", default="")
    args = parser.parse_args(argv)
    root: Path = args.root
    path = root / REGISTRY

    if args.cmd == "check":
        problems = check_all(root)
        for problem in problems:
            print(problem, file=sys.stderr)
        errors = sum(p.error for p in problems)
        print(f"seed registry: {errors} error(s), {len(problems) - errors} warning(s)")
        return 1 if errors else 0
    registry = load(path)
    if args.cmd == "next":
        print(registry["next_fresh"])
        return 0
    if args.cmd == "claim":
        seeds = claim(registry, args.spec, args.roles, args.simulator)
        print(" ".join(f"{r}={s}" for r, s in zip(args.roles, seeds, strict=True)))
    elif args.cmd == "reuse":
        reuse(registry, args.seed, args.spec, args.simulator, args.note)
    problems = [p for p in check_registry(registry) if p.error]
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1
    path.write_text(dumps(registry))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
