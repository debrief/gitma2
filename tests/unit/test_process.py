"""The seed registry and the registration linter (src/tma2/process)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from tma2.process import reglint, seeds

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "registration"


def _registry() -> dict[str, Any]:
    return seeds.load(ROOT / seeds.REGISTRY)


def _errors(problems: list[seeds.Problem]) -> list[str]:
    return [p.message for p in problems if p.error]


def test_committed_registry_passes() -> None:
    assert _errors(seeds.check_all(ROOT)) == []


def test_committed_registry_is_canonical() -> None:
    path = ROOT / seeds.REGISTRY
    assert path.read_text() == seeds.dumps(json.loads(path.read_text()))


def test_second_claim_by_another_spec_is_refused() -> None:
    reg = _registry()
    entry = next(e for e in reg["seeds"] if e["seed"] == 375)
    entry["uses"].append({"spec": "042", "role": "test", "simulator": "man2"})
    assert any("claimed by more than one spec" in m for m in _errors(seeds.check_registry(reg)))
    entry["conflict"] = "recorded"
    assert _errors(seeds.check_registry(reg)) == []


def test_reuse_as_development_is_allowed() -> None:
    reg = _registry()
    seeds.reuse(reg, 375, "042", "man2", "development on a spent seed")
    assert _errors(seeds.check_registry(reg)) == []
    with pytest.raises(ValueError):
        seeds.reuse(reg, 10_000, "042", "man2", "")


def test_claim_takes_next_fresh_in_order() -> None:
    reg = _registry()
    first = reg["next_fresh"]
    got = seeds.claim(reg, "042", ["tuning", "validation", "test"], "man2")
    assert got == [first, first + 1, first + 2]
    assert reg["next_fresh"] == first + 3
    assert _errors(seeds.check_registry(reg)) == []
    with pytest.raises(ValueError):
        seeds.claim(reg, "042", ["development"], "man2")


def test_gap_and_order_are_errors() -> None:
    reg = _registry()
    reg["next_fresh"] += 1
    assert any("gaps" in m for m in _errors(seeds.check_registry(reg)))
    reg = _registry()
    reg["seeds"][0], reg["seeds"][1] = reg["seeds"][1], reg["seeds"][0]
    assert any("increasing order" in m for m in _errors(seeds.check_registry(reg)))


def test_unregistered_config_seed_is_found(tmp_path: Path) -> None:
    reg = _registry()
    (tmp_path / "configs" / "x").mkdir(parents=True)
    (tmp_path / "configs" / "x" / "plan.json").write_text(
        json.dumps({"stages": {"test": {"seed": reg["next_fresh"]}}, "dev": {"seed": 3}})
    )
    problems = seeds.check_configs(reg, tmp_path)
    assert len(problems) == 1 and str(reg["next_fresh"]) in problems[0].message


def test_agents_prose_must_agree(tmp_path: Path) -> None:
    reg = _registry()
    (tmp_path / "AGENTS.md").write_text(
        "old: the next fresh seed is 3. now the next fresh seed is 9"
    )
    assert seeds.check_agents_prose(reg, tmp_path)
    (tmp_path / "AGENTS.md").write_text(f"the next fresh seed is {reg['next_fresh']}")
    assert not seeds.check_agents_prose(reg, tmp_path)


def _clean() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURES / "clean.json").read_text())
    return data


def _with_claims(reg: dict[str, Any]) -> dict[str, Any]:
    """A seed registry in which the clean fixture's spec claimed its seeds."""
    registry = copy.deepcopy(_registry())
    want = reg["seeds"]
    registry["seeds"] = [e for e in registry["seeds"] if e["seed"] not in want.values()]
    for role, seed in want.items():
        registry["seeds"].append(
            {"seed": seed, "uses": [{"spec": reg["spec"], "role": role, "simulator": "man2"}]}
        )
    return registry


def _rules(problems: list[seeds.Problem], error: bool = True) -> set[str]:
    return {p.message.split("]")[0].lstrip("[") for p in problems if p.error == error}


def test_template_and_clean_fixture_agree() -> None:
    template = json.loads((ROOT / ".specify" / "templates" / "registration.json").read_text())
    assert template == _clean()


def test_clean_registration_has_no_findings() -> None:
    reg = _clean()
    assert reglint.lint(reg, _with_claims(reg)) == []


def test_seeds_must_be_this_specs_fresh_claims() -> None:
    reg = _clean()
    assert "L1" in _rules(reglint.lint(reg, _registry()))
    reg["seeds"]["test"] = 375  # spec 041's test seed
    assert "L1" in _rules(reglint.lint(reg, _with_claims(_clean())))


def test_spec041_retrofit_is_caught() -> None:
    reg = json.loads((FIXTURES / "spec041-retrofit.json").read_text())
    problems = reglint.lint(reg, _registry())
    messages = [p.message for p in problems if p.error]
    assert any("[L6]" in m and "acceptable side" in m for m in messages)
    assert {"L3", "L6", "L8"} <= _rules(problems)
    assert {"L3", "L5", "L7", "L10"} <= _rules(problems, error=False)


@pytest.mark.parametrize(
    ("change", "rule", "error"),
    [
        (lambda r: r.update(unit="row"), "L2", True),
        (lambda r: r.update(chained=True), "L9", True),
        (lambda r: r["estimands"][0]["reports"].append("trim_best"), "L4", True),
        (lambda r: r["estimands"][0]["reports"].remove("share_2x_worse"), "L3", True),
        (lambda r: r["estimands"][0]["reports"].remove("bound_thirds"), "L5", False),
        (lambda r: r["estimands"][0]["of"].append("ghost"), "L10", True),
        (lambda r: r["estimands"][0]["tuning"].update(fires=False), "L8", True),
        (lambda r: r["estimands"][0].pop("tuning"), "L7", True),
        (lambda r: r["estimands"][0]["tuning"].update(point=1.01), "L7", False),
        (lambda r: r["estimands"][1]["rule"].update(require="upper_below"), "L6", True),
        (lambda r: r["estimands"][0]["rule"].update(kind="harm"), "L6", True),
        (lambda r: r["estimands"][0].pop("higher_is"), "L6", True),
        (lambda r: r["soundness"][0].pop("expected_under_own_model"), "L11", True),
        (lambda r: r["soundness"][0].update(fault_tested=False), "L11", True),
        (lambda r: r["forecasts"][0].update(written="2026-12-01"), "L12", False),
        (lambda r: r["estimands"][0].update(thresholds=[60, 120]), "L13", False),
    ],
)
def test_each_rule_fires(change: Any, rule: str, error: bool) -> None:
    reg = _clean()
    claims = _with_claims(reg)
    change(reg)
    assert rule in _rules(reglint.lint(reg, claims), error=error)


def test_cli_exit_codes(tmp_path: Path) -> None:
    (tmp_path / "configs").mkdir()
    reg = _clean()
    (tmp_path / "configs" / "seeds.json").write_text(seeds.dumps(_with_claims(reg)))
    good = tmp_path / "good.json"
    good.write_text(json.dumps(reg))
    assert reglint.main([str(good), "--root", str(tmp_path)]) == 0
    reg["unit"] = "row"
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(reg))
    assert reglint.main([str(bad), "--root", str(tmp_path)]) == 1
