# Implementation Plan: ctl v2

**Spec**: [spec.md](spec.md) · **Date**: 2026-11-30

## Summary

Prior version 4 is version 3 with six repairs, each behind its own switch (`prior.REPAIRS`)
so that each can be measured alone. The main one ("quad") replaces version 3's pairing of each
non-Gaussian factor with a volume by an integral: the bearings, the state's prior and the
interior legs are expanded as a Gaussian at the posterior fit, as before, and each manoeuvre's
factor (size, sign, duration given size) and the first leg's are integrated by quadrature
against that Gaussian's marginal, inside the solver's box (`timelate/evidence4.py`). A test
oracle integrates every block jointly on a whitened grid. `ctl v2` is `ctl` with version 4
(`timelate/ctl2.py`, equal to `ctl` without the "start" repair). A development run on spent
seed 341 measures each repair alone and all together against `ctl` (runner `run11`); the
comparison `ctl v2` ÷ `ctl` is then registered and run on validation seed 376 and test seed 377.

## Fixed before the development run

- **Tolerance (FR-008): 0.5 nat.** Version 4 must be within 0.5 nat of the brute-force
  integral on every test history (`tests/unit/test_evidence4.py`). Version 3 misses by 1 to 3.5
  nats at the floor and the edges (spec 015's panel); 0.5 separates the two. Measured before
  fixing it: interior and edge cases agree within 0.02; at the duration floor the factorised
  integral differs from the joint one by 0.22 (start and duration are correlated there).
- **The repairs and how each is measured alone.** "both" and "speed" change the factor that
  "quad" integrates; their version 3 form is the pairing "quad" replaces, so each is measured
  on top of "quad" (`quad+both`, `quad+speed`). The others alone are version 3 plus that
  repair.

| Repair | Defect (panel) | Confirmed in the code | Test |
|---|---|---|---|
| quad | edges and the 10–900 s box mis-paired | `open_precision`: volume = 1/density | brute force, 9 histories |
| both | combined manoeuvre: no acceleration limit; duration law the turn's | `log_prior`, `prior_residuals` | Monte Carlo of the generator's max; residual |
| speed | speed after a change unpaired; sign ½ near the range's ends | `log_prior` | sign odds near the top of the range |
| tail | `_leg_tail` is 0 for periods ≥ 5,868 s | linspace upper limit | closed form against quadrature; 2-hour leg term |
| short | interior legs under the minimum lose curvature | √(z²+d²) has zero slope at the minimum, so Gauss–Newton drops 1/s² | curvature against the density's |
| start | no-manoeuvre history from one start | `elimination_path` refits from the history before | best start beats a bad one |

## Development run (spent seed 341, spec 016's test seed)

Plan `configs/timelate/tl-r-dev.json`, run `configs/timelate/runs/tl-r-dev.json`; splits man2,
shift, quiet, man2-out, man2-corr; 48 periods each. Systems: `ctl`, `quad`, `quad+both`,
`quad+speed`, `tail`, `short`, `start`, `ctl-v2`. Readings (`study11`): `ctl` ÷ system in range,
course and speed (paired, with median, shares, a 10% both-end trim and thirds of the bound),
held-course false-manoeuvre rate, one-manoeuvre targets called quiet, first candidate right,
declared right, time.

## Registered comparison

After the development record: a decision record with `registration.json` passing
`tma2-reglint`, plan `configs/timelate/tl-r.json` (two systems, `ctl` and `ctl-v2`; splits man2,
shift, man2-out, man2-corr, quiet). The rule is `study11.rule_output`; its margin and splits
are fixed in the decision record from the development run's spread, never from validation.
Validation seed 376 checks the run completes and the soundness of the readings; test seed 377
is scored once.

## Constitution check

| Principle | How it is met |
|---|---|
| Types once in LinkML | Shard headers are the existing `TimeLateShardHeader`; records are JSON. |
| Seeded randomness only | Data from `tma2-generate`; quadrature is deterministic. |
| Declared physics layer | The arc model's declared track, as `ctl`. |
| References on the same rows | C″ and every variant on the same periods in one job. |
| Efficiency per slice | Ratios by thirds of the period's bound. |
| Three seeds | Not applicable: nothing trained. |
| Mock data only | Simulator data only. |

## Stop conditions

- Version 4 outside the tolerance on any test history: stop and repair before any run.
- `solve_ctl2` without "start" differs from `solve_ctl`: stop.
- Version 4's search more than five times `ctl`'s time per period on the development run: the
  registered run is sized down before registration, not after.
