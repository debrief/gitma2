# Implementation Plan: a following gate and a last look at "no manoeuvre"

**Branch**: `claude/lucid-wright-y1xstj` | **Date**: 2026-11-29 | **Spec**: [spec.md](spec.md)

## Summary

Read two new declarations from the cut control's stored elimination path: a scan gate with two
threshold levels chosen by the row's own error estimates, and a last comparison with "no
manoeuvre". Choose settings on spent seeds 321 and 375, register, score fresh seed 376 once
under six conditions with every control read from the same searches.

## Technical Context

- Python 3.12, NumPy; the time-late search and `headroom/hard.py` unchanged.
- CI: `sl.yml` tool `hcut` (paths), `headroom.yml` (the systems beside).
- Nothing trained; no GPU; no money.

## Constitution Check

- Types once in LinkML: no new record type (path records are spec 041's).
- Seeded randomness only: seeds 321, 375 (spent), 376 (fresh).
- The reported estimate comes from a declared physics layer: the arc model's state, as spec 039.
- References on the same rows: FR-013, R6.
- Decision record before the fresh seed: FR-020.
- Panel: three reviewers (a registered study, as specs 038 to 041).

Pass.

## Structure

```
src/tma2/headroom/follow.py          Follow, flagged, threshold, declare
src/tma2/cli/hpredict.py             --cut '{"follow": {...}}'
tests/unit/test_headroom_follow.py
configs/gc/conditions.json           six conditions (one new: cbs-central)
configs/gc/protocol.json             grid, selection rule, registered setting, stages
configs/sl/runs/gc-*.json            path runs
configs/headroom/gc-test-man.json    the systems beside
scripts/research/gc_eval.py          every setting from stored paths; tables
scripts/research/gc_rules.py         the rule on the test record
scripts/research/gc_plan.py          run files and plans from the protocol
scripts/research/gc_digests.py       the decision record's bound files
scripts/research/gc_charts.py        figures
experiments/<date>-gc-dev/           development (321, 375)
experiments/<date>-gc-decision/      decision record
experiments/<date>-gc/               the quoted record (376)
```

## Steps

1. Module, tests, hpredict hook.
2. Path runs on spent seed 375 under single kinds and `cbs-central`.
3. `gc_eval.py`; development record; the selection rule returns a setting or the stop rule fires.
4. Decision record with forecasts; bound files.
5. Seed 376: paths (held and manoeuvring, six conditions) and the systems beside.
6. Rule, tables, flags, parts, matching; three reviewers; owner page; write-up; slides.

## Risks

- The gate's gain under the primary condition is its outliers (R2): scored, not assumed away.
- 84 path shards on CI at 20 concurrent jobs: launched in two runs, one after the other.
- A cost near 4% reads "not bounded" (R7); the selection line is 3% for that reason.
