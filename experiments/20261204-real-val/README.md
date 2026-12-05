# Spec 049 validation (seed 382): soundness passed

Decision record `experiments/20261204-real-decision/` (with addendum 1). Shards from CI runs
47332402017 and 47396637960, scored together by CI 47439862672
(`results/timelate-r-a-val-47439862672`); readings by `tma2.real.study` at be37ffb5 into
`summary.json`. 97 paired periods on 11 validation days: periods 9 and 19 left out under
addendum 1 (11 derived manoeuvres each), period 75 unpaired (its real solve was cancelled).

**S1 passes**: the twins' told-history reference reads 1.08 (band 0.8 to 1.6). On real periods
it reads 16.6 (reported only: no reference on real data).

Reported only; the test decides:

| | range | course | speed |
|---|---|---|---|
| R1 `ctl` real ÷ twin | 2.41 [1.80, 3.48], median 2.23 | 2.09 [1.65, 2.92] | 4.99 [3.90, 6.63] |
| R2 C″ ÷ `ctl`, real | 1.28 [0.96, 1.60], median 1.11 | 1.40 [1.13, 1.63] | 1.11 [0.89, 1.36] |
| R3 `ctl` ÷ re-fitted-prior search, real | 1.13 [0.93, 1.38], median 1.02 | 1.00 [0.90, 1.17] | 1.21 [1.04, 1.40] |

Beside, on real periods (twins in brackets): C″ ÷ `ctl` is R2 above (4.40); IMM ÷ `ctl` 6.7 (21.9); EKF ÷
`ctl` 2.3 (27.0); one leg ÷ `ctl` 2.9 (83).

At 97 periods R1's lower limit is above 1.5; R2's and R3's intervals contain 1. The test has
about four times the periods.
