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

What (b) passing means: **a cost above 5% is not shown.** It does not mean accuracy is kept. The
hardening costs accuracy, separated from zero on both conditions (4.9% clean, 6.4% primary; the
forecast for primary was 2 to 5%), and a test of "under 5%" would fail on both. The rule put the
burden of proof on harm and, at these interval widths, would pass any cost up to about 8%; and
the setting was chosen as the lowest false rate *within* the 5% line on seed 321, which picks the
setting whose cost estimate was most favourably wrong (1.042 and 1.049 there). The panel's
wording: by the registered rule, hardened preferred; the cost is about 5% on three seeds.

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

Read with care (panel): the unhardened control "found" 26% of undetectable changes on clean
data against a chance rate of 29%, so it was finding none of them, and the rise to 86% missed
is fewer declarations making fewer chance matches. Detectable misses are compared unpaired
(4.9% and 5.1% clean, 9.7% and 12.4% primary, overlapping intervals): no change is shown. So the
matching does not say what the 5% consists of. Between the two cut controls the chance rates are
equal and the comparison stands; against C″ under the primary condition (chance 0.51) it does not.

## The fine-tuned regressors (scored beside; left out of the first record)

| Range, system ÷ regressor | clean | primary |
|---|---|---|
| cut-ctl | 1.080 [0.998, 1.172] | 1.384 [1.281, 1.502] |
| cut-hard | 1.130 [1.042, 1.227] | 1.475 [1.362, 1.594] |
| T0 | 0.963 | 1.063 |

The hardening turns "not separated from the regressor on clean data" into "regressor better" in
range. In course and speed on clean data `cut-hard` is ahead (0.82 and 0.67); under the primary
condition the regressor is ahead in all three (1.50, 1.15, 1.07).

## After the panel (post hoc; [supplement.md](supplement.md), `scripts/research/hc_supplement.py`)

**What a false manoeuvre costs.** On the held-course engagements, `cut-hard` ÷ `cut-ctl` in
error against the truth:

| | range | course | speed |
|---|---|---|---|
| clean | 0.969 [0.947, 0.989] | 0.936 | 0.935 |
| outliers | 0.959 | 0.897 | 0.924 |
| correlated | 0.925 | 0.832 | 0.870 |
| primary | 0.870 [0.817, 0.921] | 0.691 [0.626, 0.753] | 0.814 [0.755, 0.869] |

Where the unhardened control declared a manoeuvre on a quiet target under the primary
condition, its median error was 2.4 times (range) and 6.2 times (course) what it was where it
did not. So, in one currency: on quiet targets under the primary condition the hardening gains
13% in range and 31% in course; on manoeuvring targets it costs 6% in range. The two populations
share a geometry (their ranges files differ only in the target's leg length).

**Share of scored moments with a false manoeuvre** (FR-010): primary 0.448 → 0.217; clean
0.067 → 0.001. Under the primary condition two thirds of the hardened control's false moments
carry two or more manoeuvres (0.143 of 0.217), and the rate rises with the length of history
(0.17 under 40 minutes, 0.30 from 60 to 90): the declaration walks the path greedily and a
history with several manoeuvres can stop it before "no manoeuvre" is ever considered.

**Who pays on manoeuvring targets.** 76% of engagements are unchanged by the hardening on clean
data and 56% under the primary condition; among those that change the ratio is 1.23 and 1.16;
trimmed 5% at both ends it is 1.02 and 1.04. The cost is a tail: about one engagement in 25 is
twice as bad.

**C with edited bearings ÷ `cut-hard`**: 1.47 clean, 1.22 [1.12, 1.33] primary. Under the
primary condition about half of the hardened control's log lead over C″-robust is wild-bearing
editing, as in spec 039.

## The whole grid on this seed (post hoc; [posthoc-grid/tables.md](posthoc-grid/tables.md))

After the panel: the whole development grid on seed 375, now spent, from one stored path
per estimate (`sl/hc-post-man` 46297902461, `sl/hc-post-held` 46297896885, commit 23da6a23; `hc_eval.py`). These are new searches on other
machines, so the registered pair re-reads as 0.333 false and 1.061 clean, 1.058 primary, against
0.320, 1.049 and 1.064 in the quoted run. Nothing here is a decided figure.

| margin | quiet | gate | false, primary | false, clean | range cost, clean | range cost, primary |
|---|---|---|---|---|---|---|
| 1 | 0.01 | none (unhardened) | 0.620 | 0.172 | 1.000 | 1.000 |
| 5 | 0.01 | none | 0.384 | 0.000 | 1.037 | 1.022 |
| 5 | 0.1 | none | 0.347 | 0.000 | 1.045 | 1.048 |
| 5 | 0.5 | none (registered) | 0.333 | 0.000 | 1.061 | 1.058 |
| 8 | 0.01 | none | 0.286 | 0.000 | 1.085 | 1.052 |
| 1 | 0.01 | whole history, 60 | 0.192 | 0.000 | 1.066 | 1.011 |
| 1 | 0.01 | whole history, 115 | 0.027 | 0.000 | 1.126 | 1.031 |

- On this seed the registered pair is outside its own 5% line, and the rule would have chosen
  margin 5 with a quiet probability of 0.1. That is the selection effect the panel described.
- The margin does the work. Raising the quiet probability from 0.01 to 0.5 at margin 5 buys
  five points of false rate (0.38 to 0.33) for two to four points of range cost.
- The whole-history scan gate at 115 removes nearly all false manoeuvres under the primary
  condition (0.03) for 3% in range there, and costs 13% on clean data, where 115 is far above
  what the null needs (spec 040: 95th percentile 10 on clean data, 113 primary). A gate whose
  threshold follows the error condition is the obvious next thing to try, and this table is one
  spent seed's reason to expect something from it, not a result.
- The short-window gates are not usable as built (range error three to seven times worse): they
  veto every manoeuvre older than the window.

## What this supports

By the registered rule the hardened control is preferred to the unhardened one. Within this
simulator, the stricter declaration halves the cut control's false manoeuvres on quiet targets
under the primary error condition (0.62 → 0.32 of engagements; 0.45 → 0.22 of scored moments)
and brings them to 3% or under in the other three conditions, improves its estimates on those
targets, and costs about 5% in range on manoeuvring targets on three seeds (8% in course on
clean data; about 10% in range where the bound is tight under the primary condition).

## What it does not

- **A usable false-manoeuvre rate under bearing errors.** One quiet target in three still gets
  one; C″ on clean data gives 0.3%. No system scored has a usable rate under the primary
  condition (C″ 0.95). The hardened control is the least bad, not a candidate.
- **That margin 5 with quiet 0.5 is the right setting.** On seed 321 margin 5 alone (quiet 0.01)
  gave 0.31 false at a 1% cost; quiet 0.5 bought 0.27 for 4 to 5%. Only the registered pair was
  scored in the quoted run (the post-hoc grid above has the rest: 0.38 at 2 to 4%). A quiet probability of 0.5 is a prior that half of targets never manoeuvre:
  knowledge of this evaluation's design, not of Annex B.
- **The other measures the spec named.** The scan gate was tried only at fixed thresholds taken
  from the primary-condition null (so it cost 9% on clean data while giving the lowest false
  rate of all, 0.04); the "short-window check" was a global veto, not a check at the declared
  manoeuvre; editing and the effective sd were never switched. Only the margin and the quiet
  probability were tested.
- **The cost of an estimate** (FR-020, FR-021, SC-003): not measured in this run; "about 20 s"
  is development's figure from shared runners. The warm start is a different estimator whose
  mean difference from the full search changes sign between seeds (1.077 [1.013, 1.145] on seed
  374; 0.981 [0.937, 1.028] here; it declares more a row on held course, 0.54 against 0.42) and
  is not characterised. Its pairs rest on 499 of 500 engagements.
- **"1.46 to 1.50 times better than C″-robust"** is a geometric mean on this seed (1.27 and
  1.29 on seed 374; the forecast of 1.2 to 1.35 was wrong here). The systems differ in motion
  model, prior, search and editing; against C with edited bearings it is 1.22 under the primary
  condition; where C″-robust is within 1.25 of T0 (classified on earlier rows) it is 1.1 to 1.2.
- `cut-ctl` and `cut-hard` ran as separate jobs, so each paired figure compares two searches
  (noise, not bias). Conditions ran on different CPU families; no cross-condition difference is
  a result. The four held-course conditions are the same 297 engagements.
- Miss rates are flattered by chance matches. "Detectable" is spec 040's single-omission cost;
  the 115 threshold is from the edited scan while costs are on unedited bearings.
- T0 is an oracle told true times, not a bound. The cut control was built on this generator.
  Bearings lost in ownship's turns are not simulated. In `decomp.json` the `share_twice_as_*`
  fields read the other way round from this page.
- Nothing is carried: C″ stands unless the owner says otherwise.
