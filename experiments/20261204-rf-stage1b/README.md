# Spec 050 stage 1b: the refining model on the full mix, one seed

A development reading on spent seed 341 under the protocol `configs/rf/stage1b.json`, fixed
before the model was trained. Not a registered result: one training seed, periods looked at
many times, no twin at this mix.

**Outcome: mixed, by the protocol's reading. The precision gain survives the full mix (held
course 0.83, Annex B 0.85, both over their lines) and the model is at 1.10 [0.99, 1.23] of the
control in range on the shifted split, but its course and speed there are wholly below 1
(0.86 [0.75, 0.98], 0.84 [0.73, 0.95]). The protocol gives no recommendation for three seeds.**

## Run

Plan `configs/regress/rf-s1b-geo.json`, Actions run 47295797999, commit 188bfbb, results on
`results/gputrain-rf-s1b-geo-47295797999` (`run.json` here is its record), weights
`9e875ff73a72…`. Two segments of 13,500 s on a T4 with four cores; **stopped by the time limit
at update 29,759 of 32,000** (7.6 million periods), so the learning-rate schedule did not
finish. Money: 6.53 dollars by the ledger; December's total 12.69 of the 13 approved.

## Reading (`tables.md`, `summary.json`; control ÷ model, paired per period, above 1: model better)

| Split (periods) | Spec 016's model (12.5 M periods, one pass) | Stage 1 model (two families) | This model, range | Course | Speed | Twice as bad |
| --- | --- | --- | --- | --- | --- | --- |
| Held course (263) | 0.62 | 0.88 | 0.83 [0.73, 0.93] | 0.58 | 0.72 | 24% |
| Annex B (374) | 0.71 | 0.79 | 0.85 [0.76, 0.95] | 0.74 | 0.72 | 27% |
| Shifted (365) | 1.01 | 1.00 | 1.10 [0.99, 1.23] | 0.86 | 0.84 | 18% |
| Shifted 2 (375) | 0.60 | 0.64 | 0.76 [0.68, 0.85] | 0.51 | 0.63 | 31% |
| Correlated, mild (186) | 0.86 | 0.73 | 0.96 [0.83, 1.13] | 0.85 | 0.80 | 23% |
| Correlated (278) | 0.99 | 0.75 | 1.03 [0.91, 1.16] | 0.89 | 0.89 | 20% |
| Outliers (278) | 0.63 | 0.63 | 0.85 [0.74, 0.98] | 0.69 | 0.72 | 33% |
| Outliers, harsh (186) | 0.67 | 0.42 | 0.87 [0.73, 1.03] | 0.68 | 0.68 | 30% |
| Bias (278) | 0.92 | 1.02 | 1.03 [0.91, 1.16] | 0.98 | 0.89 | 19% |

Protocol's reading: held course at least 0.80 (0.83, yes); Annex B at least 0.75 (0.85, yes);
shifted at least 1.00 in range (1.10, yes) with course and speed not wholly below 1 (both are
wholly below: no). Not "continue", not "stop": **mixed**.

- Against spec 016's model on the same mix, the refining model is ahead on every split with
  six tenths of the periods (the two were not compared as a pair; the intervals overlap on the
  shifted, correlated and bias splits).
- Passes: held course 0.45, 0.74, 0.81, 0.83; shifted 0.93, 1.05, 1.09, 1.10. Pass 4 adds little.
- The check holds: spec 016's model through this path equals its stored errors to 3.4e-5.

## What it does not show

- **It beats the control nowhere.** No interval lies wholly above 1 in range; in course and
  speed the model is behind on every split, and wholly below 1 on seven of nine in course.
- **The shifted figure is a loose-bound figure.** By thirds of the bound: 0.74 where it is
  tight, 1.26 and 1.43 where it is middling and loose. The model's range efficiency on tight
  rows there is 2.89 against the control's 2.49. As in spec 016, a win where the fit is weakly
  determined cancels a loss where it is well determined.
- **1.10 is inside what knowing the simulator explains.** The model met randomised target
  statistics in training; the classical search told the split's own prior is 1.15 to 1.17 of
  the control. Nothing here shows more than a learned prior. On shifted 2, the busier split,
  the model is at 0.76.
- **Held course fell from 0.88 to 0.83** against stage 1's model, which trained only on held
  course and Annex B; the mix costs something there (Annex B rose from 0.79 to 0.85, with
  twice the periods).
- **The error splits lie inside the training ranges** (bias apart); the control was not built
  on them by training. Level under correlated errors (1.03) is not a mismatch result.
- **One seed**, spent periods, a truncated schedule, and no twin at this mix: that the
  geometry is what helps here rests on stage 1's twin.
- Validation was still falling slowly at the end (median |ln range error| 0.060 at update
  26,000, 0.058 at 29,000): more data would help by an unknown, probably small, amount.

## What three seeds would and would not buy

Stage 2's first criterion (control ÷ model wholly above 0.95 in range, course and speed on
Annex B and held course) would fail today by a wide margin (0.83 and 0.85 in range, 0.58 and
0.74 in course). Three seeds of this configuration would register that failure, not reverse
it. What might change the picture is untested: the arc layer fitted at the model's own track
(spec 016's read-out), the model as a start for the control's search, or several times the
data.
