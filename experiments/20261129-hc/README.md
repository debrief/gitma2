# Spec 041: the hardened cut control on fresh seed 375 (scored once)

**Question.** Can the cut control's false manoeuvres on targets that hold their course be
removed by classical means without giving back its accuracy on targets that manoeuvre?

**System.** `cut-hard`: the cut control of spec 039 with its declaration at margin 5 and quiet
probability 0.5 (unhardened `cut-ctl`: 1 and 0.01). Chosen on spent seed 321 by a rule fixed
beforehand, checked on spent seed 374. Decision record `../20261129-hc-decision/` (bound files
unchanged: `scripts/research/hc_digests.py ../20261129-hc-decision --check`).

**Data and runs** (commit 5d0e25de): manoeuvring, 500 engagements, clean and `all-central`
(`headroom/hc-test-man`, 46270091375); held course, 297 engagements after 3 with a target change
are left out, four conditions (`headroom/hc-test-held`, 46270084971); omission costs
(`sl/hc-test-omit`, 46270095361); scan records for the exclusion (`sl/hc-test-scan`,
46270100884, in `scan/`). Tables: [held.md](held.md), [man/tables.md](man/tables.md),
[match.md](match.md); the rule: [rules.json](rules.json).

## The trade rule

- (a) Held course under the primary condition, share of engagements with a false manoeuvre:
  `cut-ctl` 0.623 [0.566, 0.673], `cut-hard` 0.320 [0.269, 0.374]; paired difference
  −0.303 [−0.350, −0.249]: wholly below 0. **Holds.**
- (b) `cut-hard` ÷ `cut-ctl` in range on manoeuvring engagements: 1.049 [1.023, 1.079] clean,
  1.064 [1.031, 1.099] primary: neither interval wholly above 1.05. **Holds.**
- **Outcome: hardened preferred.** Forecast: the same.

What (b) passing means and does not: the hardening costs accuracy, and the cost is separated
from zero on both conditions (about 5% clean, 6% primary; the forecast for primary was 2 to 5%).
The rule asked only that the cost not be shown to exceed 5%, and it is not shown to. The median
engagement is unchanged (1.00); 4 to 5% of engagements are twice as bad and 1 to 2% twice as good.

## Held course: share of engagements with a false manoeuvre

| | C″ | C, edited | cut-ctl | cut-hard | cut-hard-warm |
|---|---|---|---|---|---|
| clean | 0.003 | 0.003 | 0.178 [0.138, 0.222] | 0.003 [0.000, 0.010] | 0.003 |
| outliers | 0.805 | 0.040 | 0.212 | 0.020 [0.007, 0.037] | 0.017 |
| correlated | 0.778 | 0.778 | 0.310 | 0.027 [0.010, 0.047] | 0.013 |
| primary | 0.949 | 0.788 | 0.623 | 0.320 [0.269, 0.374] | 0.323 |

## Manoeuvring: against the solve told the true manoeuvre times (T0, an oracle)

| Range, system ÷ T0 | clean | primary |
|---|---|---|
| cut-ctl | 1.125 [1.041, 1.221] | 1.309 [1.215, 1.416] |
| cut-hard | 1.181 [1.088, 1.282] | 1.392 [1.288, 1.507] |
| cut-hard-warm | 1.178 [1.073, 1.287] | 1.361 [1.251, 1.483] |
| C, edited bearings, robust solve | 1.725 | 1.705 |
| C″-robust | 1.724 [1.585, 1.881] | 2.067 [1.899, 2.257] |

- C″-robust ÷ `cut-hard`: range 1.464 [1.354, 1.588] clean, 1.496 [1.372, 1.634] primary;
  course 1.43 and 1.48; speed 1.66 and 1.30. By thirds of the range bound (tight, middle, loose):
  1.74, 1.48, 1.33 clean; 1.89, 1.27, 1.33 primary.
- `cut-hard` ÷ `cut-ctl` in course and speed: 1.083 [1.048, 1.119] and 1.032 [1.004, 1.059]
  clean; 1.005 and 1.022 primary. By thirds, range: 1.02, 1.05, 1.04 clean; 1.10, 1.04, 1.09
  primary.
- `cut-hard-warm` ÷ `cut-hard`: 0.997 [0.944, 1.053] clean, 0.981 [0.937, 1.028] primary in
  range: level. (On seed 374 it was 1.077 [1.013, 1.145] under the primary condition; the
  forecast of 1.03 to 1.10 was wrong. Two seeds disagree.)

## Matching, one to one (1,173 true changes begun by a scored row)

| | C″ | cut-ctl | cut-hard |
|---|---|---|---|
| clean: detectable changes missed | 0.165 [0.140, 0.189] | 0.049 [0.035, 0.064] | 0.051 [0.036, 0.067] |
| clean: undetectable changes missed | 0.882 | 0.744 [0.695, 0.789] | 0.858 [0.817, 0.898] |
| clean: declared spans matched to no change, a row | 0.39 | 0.14 | 0.11 |
| primary: detectable changes missed | 0.233 | 0.097 [0.075, 0.119] | 0.124 [0.100, 0.150] |
| primary: undetectable changes missed | 0.636 | 0.710 | 0.784 |
| primary: declared spans matched to no change, a row | 1.92 | 0.46 | 0.32 |
| chance of "finding" a change (clean; primary) | 0.32; 0.51 | 0.29; 0.31 | 0.28; 0.28 |

The hardening gives up weak changes (clean: 74% → 86% of undetectable changes missed) and, on
clean data, no detectable ones (4.9% → 5.1%); under the primary condition a few (9.7% → 12.4%).

## What this supports

Within this simulator, a declaration margin of 5 with a quiet probability of 0.5 halves the cut
control's false manoeuvres on quiet targets under the primary error condition and all but
removes them under the other three, at a cost of about 5 to 6% in range on manoeuvring targets.
The hardened control is 1.46 to 1.50 times better than C″-robust in range.

## What it does not

- A third of quiet targets still get a false manoeuvre under the primary condition.
- The cost is real, not "none": the rule's line was 5% and the points are at 4.9% and 6.4%.
- Every miss rate is flattered by chance matches (about three in ten for every system; one in
  two for C″ under the primary condition). "Detectable" is spec 040's single-omission cost, read
  at the last scored row, with its known limits; the primary-condition threshold (115) is from
  the edited scan while costs are on unedited bearings.
- T0 is an oracle told true times, not a bound. The cut control was built on this generator
  and no split lies outside its prior. Bearings lost in ownship's turns are not simulated.
- An estimate takes about 20 s on a CI runner. Seconds were not measured in this run.
- Nothing is carried: C″ stands unless the owner says otherwise.
