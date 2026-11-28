# Implementation Plan: steady-leg headroom

**Spec**: [spec.md](spec.md) · **Inputs**: [owner-draft.md](owner-draft.md), [e0.md](e0.md),
research notes 14 and 15 · **Date**: 2026-11-28

## Summary

Three measurements on repository data, no detector built and nothing trained. E1: how strongly
the bearings say each true change happened (its omission cost), against whether C″, C with edited
bearings and the cut control found it. E2: the null distribution of a split scan on held-course
targets, which turns a threshold into a false-alarm rate. E3: what the told-truth solve loses
when its true structure is shifted, shortened, lengthened, jittered or bounded. Development on
spent seed 321; each experiment quoted once on fresh seed 374.

## Constitution check

| Principle | How it is met |
|---|---|
| Types once in LinkML | No new record types: prediction rows are the existing schema; E1 and E2 write study JSON, not typed records. |
| Seeded randomness only | Data from `tma2-generate`; the jitter variant from a seed per scenario (`alter`). |
| Declared physics layer | Every estimate is a `WhitenedLayer` solve (`BoundedLayer` subclasses it). `physics/layer.py` and `segment/` are untouched (C's `code_sha256`). |
| References on the same rows | E3 is scored by `tma2-gh` with C″, C″-robust, `c2-edit`, `cut-ctl`, T0 and the bound on the same rows. |
| Efficiency per slice | E3 ratios by thirds of the range bound (FR-033). |
| Three seeds | Not applicable: nothing trained. |
| Mock data only | Simulator data only. |

## Structure

```
src/tma2/headroom/variants.py   E3: alter() the true structure; BoundedLayer (limits by penalty rows)
src/tma2/headroom/omit.py       E1: omission_costs(), cutoffs()
src/tma2/detect/scan.py         E2: the linearised split scan, ownship-turn mask, window()
src/tma2/cli/{omit,scannull}.py tma2-omit, tma2-scannull
src/tma2/cli/hpredict.py        --kind bounded, --bounds, --truth-variant
.github/workflows/sl.yml        sl/<name> with configs/sl/runs/<name>.json (E1, E2 in shards)
.github/workflows/headroom.yml  E3 (plan keys bounds, truth_variant)
configs/sl/protocol.json        settings of E1 to E3; scripts/research/sl_plan.py writes E3's plans
scripts/research/sl_{plan,e1,e2,e3}.py   plans and the three readings
experiments/<date>-headroom-{e1,e2,e3}-dev/   development (seed 321)
experiments/<date>-headroom-decision/         estimands, rules, forecasts, before seed 374
experiments/<date>-headroom-{e1,e2,e3}/       quoted runs (seed 374), README each
```

## Order

1. E0 from the code (done, `e0.md`).
2. Build E3, E1, E2 with unit tests (truth isolation for the scan; causality for the omission cost).
3. Development runs on seed 321 (`headroom/sl-e3-dev`, `sl/e1-dev`, `sl/e2-dev`); read; fix what
   they show (the bounded solve's tail; the unit conversion; matching tolerance).
4. Decision record: estimands, the work order's rules on intervals, forecasts, the comparison
   written beforehand for each experiment. Nothing in the bound files changes afterwards.
5. Quoted runs once on seed 374, clean and primary, at least 500 engagements each.
6. Three reviewers; brief section 11 marked; one-page summary; write-up and slides; AGENTS.md.

## Stop conditions

- The scan's null on clean held-course data is not χ²-like (95th percentile far from about 11):
  the port is wrong; stop E2 and fix.
- A full fit's cost exceeds an omission's on noise-free bearings in more than a few percent of
  changes: the solve is not converging; E1's costs are not usable as they stand.
- T0 on development data does not reproduce spec 038's `robust-true` on seed 321: stop.
