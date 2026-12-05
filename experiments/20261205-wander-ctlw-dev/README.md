# Spec 052, T007: `ctl-w` on development data (stopped)

Development work on spent data only: spec 049's validation days, spent seed 382, stride 12. Of
100 periods, 97 have at most 10 derived manoeuvres and are read. Nothing here is a registered
result. No fresh seed was claimed, and the fresh AIS days (`real/ais-052/`) are untouched.

Run: workflow run 47509048022, results branch `results/timelate-w-dev-47509048022`, plan
`configs/timelate/tl-w-dev.json`, runner run11. Readings: `scripts/research/wander_dev_read.py`
(the rule and the tables) and `scripts/research/wander_dev_extra.py` (the rest). Every figure
below is in `summary.json`.

## The rule (plan section 5, written before the run)

Choose the k with the largest median per-period ratio `ctl` ÷ `ctl-w` on real tracks, among the
k with no median loss (median ratio ≥ 1.00) on Annex B twins. Stop before registering if no k
gives a median ratio above 1.00 on real tracks.

**No k is eligible and none beats `ctl` on real tracks. The stop line fires.**

## `ctl` ÷ `ctl-w`, range, per period

Above 1 means `ctl-w` is better.

| Targets | k | Geometric mean [95%] | Median |
|---|---|---|---|
| Real | 0.5 | 0.82 [0.73, 0.93] | 0.97 |
| Real | 1 | 0.63 [0.53, 0.77] | 0.61 |
| Real | 2 | 0.40 [0.35, 0.47] | 0.37 |
| Annex B twins | 0.5 | 0.43 [0.33, 0.55] | 0.47 |
| Annex B twins | 1 | 0.26 [0.20, 0.34] | 0.30 |
| Annex B twins | 2 | 0.19 [0.14, 0.25] | 0.23 |
| Wander twins | 0.5 | 0.73 [0.57, 0.88] | 0.80 |
| Wander twins | 1 | 0.55 [0.45, 0.64] | 0.56 |
| Wander twins | 2 | 0.39 [0.30, 0.46] | 0.37 |

- `ctl-w` is worse on every kind of target at every k, in range and course, with intervals
  wholly below 1. The loss grows with k. In speed it is worse everywhere except real tracks at
  k = 0.5 (0.94 [0.79, 1.08], not separated). At k = 0.5 on real tracks the course ratio is
  0.61 [0.53, 0.69].
- On real tracks at k = 0.5 the thirds of the bound read 0.80 (tight), 1.19 (middle) and 0.98
  (loose). The middle third's median is the only one above 1. Its geometric mean's interval is
  [0.77, 1.16] over 32 periods, and nothing was registered on it.
- **`ctl-w` loses on the wander twins as well.** The first draft read this as "the loss is not
  only a wrong wander model". The review withdrew that, for two reasons:
  - `ctl-w`'s reported track is the arc fit alone. It never adds back the wander's posterior
    mean, so it cannot follow the wander that the truth carries on real tracks and wander twins.
    `ctl` follows it, roughly, with declared manoeuvres. That alone predicts a loss on wander
    twins, larger in course than in range, growing with k.
  - Σ uses the process fitted to quiet stretches, at one intensity. The twins carry bank v2,
    which is stronger and varies from period to period by about a factor of 3 at one sd.
- **The cause is not established.** The first draft cited the leading wander mode's size: a
  singular value over the bearing sd with median 207 at k = 0.5, about 5.5 noise sds a bearing.
  The review showed that on a synthetic two-hour problem with the bank's parameters this
  leading mode lies wholly inside the span of the constant-velocity fit. It is a constant
  course offset that the fit absorbs anyway, so it says nothing about range. On that synthetic
  problem the loss of range information is real: the end range's sd over range goes from 0.022
  under white noise to 0.115 under Σ. It was not measured on the periods themselves.
- **The Annex B clause decided the outcome by construction.** Integrating out wander that is not
  there can only cost information, so "no median loss on Annex B twins" was close to
  unattainable for any k above 0. The plan promised to check that every clause could fire;
  that check was not done.
- A second, declaration-side loss is unseparated. Whitening shrinks the evidence differences
  between histories, while the margin and quiet probability were tuned on white-noise evidence.
  Misses rise with k on Annex B twins: 63, 70, 82 and 106 of 391.
- Declarations fall a little. On real periods with no derived manoeuvre, `ctl` declares 1.93
  manoeuvres a period and `ctl-w` 1.40 at k = 0.5, and the share declaring any falls from 0.83
  to 0.64. Derived manoeuvres found fall too, from 37
  to 28 of 92.
- Run time is about level: median 90 s a period for `ctl` and 99 s for `ctl-w` on real tracks.
  The comparison is loose: `ctl-w`'s time also includes its edit and reference fit.
- `ctl` throughout is the declared control `ctl-d1-q0.01`.

## What the wander twin says

These figures are `ctl` (the declared control) on the same 97 periods, real against each kind
of twin, as a ratio of errors. Above 1 means the real track is harder.

| Ratio | Range | Course | Speed |
|---|---|---|---|
| real ÷ Annex B twin | 2.49 [2.03, 3.30] | 1.95 [1.59, 2.63] | 5.07 [4.30, 6.18] |
| real ÷ wander twin | 0.70 [0.53, 1.13] | 0.46 [0.38, 0.64] | 0.83 [0.64, 1.20] |
| wander twin ÷ Annex B twin | 3.53 [2.65, 4.33] | 4.25 [3.71, 4.80] | 6.12 [4.52, 7.64] |

- Spec 049's R1 shows again on these validation days: 2.49 here, against 2.14 on its test.
- Adding the bank's wander to the Annex B twin more than closes that gap. `ctl` is worse on
  the wander twins than on the real tracks: 0.70 in range (not separated from 1) and 0.46 in
  course (separated).
- So wander of this size is enough to make `ctl` as bad as on real tracks, and more. That is
  consistent with wander carrying R1, but it does not show it. The bank's wander is too strong:
  version 2 already overshot real targets' upper quartile of 15-minute course range (17.2°
  against 9.4°, `experiments/20261205-wander-dev/`). A calibrated bank would be needed before
  the wander twin could stand in for real targets.

## Limits

- One set of spent days, 97 periods. The plan also named spec 049's test days with seed 383 as
  a confirming set. They were not run: the rule chooses k on the validation days alone, and it
  stopped there.
- Departures from the plan: shards of three periods, not five; a stride of 12 over the
  validation days; 3 of 100 periods left out for more than 10 derived manoeuvres (spec 049's
  rule).
- The grid stops at k = 0.5. A smaller k moves `ctl-w` towards `ctl` (k = 0 is `ctl`), so a
  smaller k could reach a median of about 1. A gain at a smaller k is not ruled out, but
  nothing here points to one: the median ratio rises towards 1 as k falls, from below.
  Extending the grid on these days and then choosing from it would select on the data that
  chose it.
- The CI check that `ctl-w` equals `ctl` at k = 10⁻⁹ ran with the wander factor dropped
  entirely (rank 0). It checks the plumbing exactly, and the whitened path only through the
  unit tests (`tests/unit/test_timelate_wander.py`, a dense check of the whitening and of
  log det Σ).
- The soundness check planned for validation would not have worked as written. It was spec
  049's S1, the true-history reference's median efficiency in [0.8, 1.6] on the wander twins.
  That efficiency is 7.1 here (1.12 on Annex B twins), because the bound does not know the
  wander. It would have needed redefining before registration.

## Review

One critical reviewer (fidelity and critical analysis), as spec 042 had at its development
stops: `review.md`. Every figure here matched `summary.json`. No coding bug was found. The
findings above under "loses on the wander twins", "cause" and "Annex B clause" are the review's.
