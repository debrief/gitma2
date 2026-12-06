# Spec 052, confirming read: `ctl-w-k0.25-m` on spec 049's test days

Real tracks and their Annex B twins from spec 049's test days (spent seed 383, stride 9): 395
periods on 29 days. The protocol (`protocol.md`) was committed before the run. This read
departs from step 2's stop. It was started while the owner decided, and it registers nothing.
Run: workflow run 47573115439 (AMD EPYC 7763), commit `ee5a5a9e`, plan
`configs/timelate/tl-w-confirm.json`. Read by `scripts/research/wander_dev_read.py --suffix
test`. Every figure is in `summary.json`.

## Outcome: not confirmed

`ctl` ÷ `ctl-w-k0.25-m` in range on real tracks is 1.06 [0.99, 1.14], with a median of 1.05.
The interval contains 1, so by the protocol the step-2 gain (1.26 [1.09, 1.39] on the 97
development periods) is not confirmed.

## Readings (above 1: `ctl-w` better; geometric mean [95% day bootstrap])

| | Range | Course | Speed |
|---|---|---|---|
| Real, `ctl-w-k0.25-m` | 1.06 [0.99, 1.14], median 1.05 | 0.97 [0.93, 1.02] | 1.01 [0.95, 1.08] |
| Real, `ctl-w-k0.25` (legs only) | 0.90 [0.83, 0.98] | 0.76 | |
| Annex B twins, `ctl-w-k0.25-m` | 0.89 [0.80, 1.00] | 0.73 | 0.71 |

- Real tracks, `-m`: better in 53% of periods, twice as good in 18%, twice as bad in 13%.
- By thirds of the bound: tight 1.05 [0.91, 1.23], middle 0.97 [0.87, 1.07], loose 1.18
  [1.03, 1.33]. Only the loose third is separated, and the thirds were not a decided reading.
- By derived manoeuvres: quiet 1.10 (234 periods), one or two 1.03 (91), more 0.97 (70).
- Declarations on quiet real periods: `ctl` 1.97 manoeuvres a period, `ctl-w-k0.25-m` 1.48.
- Run time, median: 85 s for `ctl`, 98 s for `ctl-w`.

## What it shows

- The development gain shrank from 1.26 to 1.06. That fits selection on the 97 periods, which
  chose the design twice (step 1's review, then the grid extended to k = 0.25).
- The read-out with the wander's mean still beats the legs alone (0.90 → 1.06), as in step 2.
- Annex B twins cost about 11% in range and about 30% in course and speed. The course and speed
  costs on wander-free targets are large; on real tracks course and speed are level.
- Fewer declared manoeuvres on quiet real periods: wander absorbs some of what `ctl` declared.
  Whether those declarations were wrong is not known: the derived table is blind to slow turns
  (spec 049's panel).

## Cautions

- One CPU family against step 2's another: run-to-run spread on this code is about 10% at k =
  0.5 (step 2's README).
- The thirds and manoeuvre splits are reported, not decided; with 70 to 234 periods each they
  are anecdotes.
