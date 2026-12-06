# Implementation Plan: ctl under bearing errors its model does not hold

**Spec**: [spec.md](spec.md) · **Date**: 2026-12-01

## Summary

Each robust part is a bearing-error model carried by the problem's sd: `timelate/robust.py`
defines `Noise`, a `float` subclass (its value is the stated sd, so every fit that treats the
sd as a number, such as the arc model's starts, is unchanged) holding the period's error model.
`retest._resid` returns `Noise.residuals(raw)` when the sd is a `Noise` and the plain
`raw / σ` otherwise, so the search's fit, its score test and both evidences (version 3 and
version 4) see the robust residuals with no other change. `log_evidence` adds one part,
`noise`, the model's normalising constant (the same for every history of a period; it makes
the evidence a proper density and does not move a comparison within the period). Without a
`Noise`, every path is `ctl` byte for byte (FR-001).

`solve_robust(pb, priors, c_states, spc, settings, parts)` is `carry.solve_ctl` with the
problem built by `robust.problem(pb, parts)` and the declaration as an argument. Runner `run12`
stores, per period and system, the whole elimination path (spans, kinds, θ and evidence parts
of each member) and every member's row errors, so that any declaration can be read offline.

## The parts (fixed before the development run is read)

Order inside `Noise.residuals`: whitening, then the bias, then the Huber cost. Residuals are in
units of the stated sd.

| Part | Model | Fixed setting | Reduces to `ctl` |
|---|---|---|---|
| whiten | error = white part (1 − s) + first-order Gauss–Markov part s with correlation exp(−Δt/τ) between valid bearings; (s, τ) from `corr.estimate` on the edited bearings, as `ctl` estimates them | used where s ≥ 0.2 (`corr.MIN_SHARE`); in place of `ctl`'s widened sd | s < 0.2: identical problem, so identical answer |
| huber | per-bearing density exp(−ρ_c(r)) / Z_c, ρ_c Huber's; least-squares residual sign(r)·√(2ρ_c(r)) | c = 2.0 (spec 010's grid, `experiments/20261110-gh-grid/`); two variants: after `ctl`'s wild-bearing editing (`huber`) and instead of it (`huber-raw`) | equal on every bearing with \|r\| ≤ 2 |
| bias | additive bias Σ β_k P_k(u), Legendre P0–P2 over the period's valid times (u in [−1, 1]); β_k ~ N(0, s_b²) independently; β marginalised exactly (Gaussian): residual [r − Φβ̂ ; β̂ / s_b], β̂ = (Φ'Φ + s_b⁻²I)⁻¹Φ'r | s_b = 1° (0.01745 rad) for every coefficient, a stated alignment error of the order of a degree; chosen knowing the generator's bias sds (0.25° to 1°), stated here as such | none needed: it is a model term, measured on clean data (fitted β̂ near 0, evidence ≈ no-bias minus its Occam factor) |
| all | edit, whiten, bias, Huber together | as above | |

The whitening runs as a scalar Kalman filter over the valid bearings (O(N); gains and
innovation variances depend only on the times, so the log-determinant is a constant of the
period). Huber after the bias projection is an approximation (β̂ is the Gaussian estimate);
with editing in front, wild bearings do not reach it. Each part's normalising constant
(−½ log det of the whitened covariance, −N log(Z_c / √2π), −½ log det(I + s_b²Φ'Φ)) is the
`noise` part.

## Declaration tuning (FR-006), on spent seed 340, written before either run is read

- Data: seed 340 (spec 016's validation seed), ordinals 0–47 of each split below.
- Grid: margin {0.5, 1, 2, 3, 5} × quiet probability {0.001, 0.01, 0.05} (quiet 0.5 is left
  out: spec 041's panel called it knowledge of the evaluation's design).
- Rule, per variant: among settings whose held-course false-manoeuvre rate on these periods is
  not above `ctl`'s at margin 1, quiet 0.01, take the one with the lowest median, over the
  manoeuvring periods of all manoeuvring splits pooled, of the period's median relative range
  error. Ties go to the setting nearest (1, 0.01) by grid steps. If none qualifies, (1, 0.01).
- `ctl` is tuned by the same rule (its own tuned setting is reported beside its standing one).

## Development run (spent seed 341, ordinals 48–95)

Plan `configs/timelate/tl-s-dev.json` (runner `run12`), run `configs/timelate/runs/tl-s-dev.json`;
tuning run `configs/timelate/runs/tl-s-tune.json` (same plan, seed 340, ordinals 0–47).

- Splits: `man2` (Annex B), `quiet` (held course), `man2-corr` (`corr-central`), `man2-out`
  (`out-central`, 2%), `man2-out5` (`out-harsh`, 5%), `man2-bias` (`bias-central`). The
  shifted prior is not a bearing-error condition and is left out.
- Systems: `ctl`, `whiten`, `huber`, `huber-raw`, `bias`, `all`.
- Readings (`study12`, extending `study11`): every system against `ctl` at `ctl`'s declaration
  and at each side's tuned declaration (FR-007): range, course and speed ratios (geometric
  mean with period bootstrap, median per-period ratio, shares better, twice as good, twice as
  bad, period count, 10% both-end trim, thirds of the bound); held-course false-manoeuvre rate;
  one-manoeuvre targets called quiet; first candidate right; declared right; time per period;
  and per period (FR-010) the error model's estimates (s, τ, bearings edited, β̂ at the declared
  history).
- Diagnostics (US1–US3): lag-one autocorrelation of the declared fit's whitened residuals on
  `man2-corr`; β̂ against the true bias's projection on `man2-bias` (truth side file); the
  share of Huber-down-weighted bearings inside true manoeuvres.

## Choice of `ctl-robust` (written before the development run is read)

Each variant at its own tuned declaration is eligible if, on `man2` and `quiet`, the
development geometric mean of `ctl` ÷ variant is at least 0.95 in range, course and speed, and
its held-course false rate is not above `ctl`'s by more than 0.02. Among eligible variants,
`ctl-robust` is the one with the highest mean log ratio in range over the four mismatch splits
pooled. If none is eligible, or the best pooled ratio is below 1.05, nothing is registered and
the development record is the result.

## Registered comparison (after the development record)

A decision record with `registration.json` passing `tma2-reglint`; plan
`configs/timelate/tl-s.json` (`ctl` and `ctl-robust`, each at its tuned declaration and `ctl`
also at its standing one); splits as the development run; validation seed 378 (run completes,
readings sound), test seed 379 scored once. Harm (FR-009): for each of `man2` and `quiet` and
each of range, course and speed, the cost ratio `ctl-robust` ÷ `ctl` must have its interval
wholly below 1.05, and the held-course false-rate difference wholly below +0.03; the sample
size is set in the decision record from the development run's spread, with the chance of
passing at the development point estimate stated.

## Constitution check

| Principle | How it is met |
|---|---|
| Types once in LinkML | Shard headers are the existing `TimeLateShardHeader`; records are JSON. |
| Seeded randomness only | Data from `tma2-generate --mismatch`; the parts are deterministic. |
| Declared physics layer | The arc model's declared track, as `ctl`. |
| References on the same rows | C″ and every variant on the same periods in one job. |
| Efficiency per slice | Ratios by thirds of the period's bound. |
| Three seeds | Not applicable: nothing trained. |
| Mock data only | Simulator data only. |

## Risks

- The correlation estimate assumes the stated sd (main's spec 042 review): an untold sd reads
  as no correlation. Out of scope here (no `sigma-*` split); recorded.
- A bias of 0.5° over periods of 40–120 min may be inseparable from range: reported, not
  claimed (spec edge case).
- A Huber cost can explain a short manoeuvre away as outliers: the down-weighted share inside
  true manoeuvres is read.

## Stop conditions

- Any part fails its reduction test (FR-005) or the evidence differs from the brute-force
  integral by more than 0.5 nat on a test case: repair before any run.
- `solve_robust` with no parts differs from `solve_ctl`: stop.
- A variant more than three times `ctl`'s time per period on the tuning run: sized down before
  the development run.
