---
title: "Hardening the cut control: false manoeuvres on quiet targets halved for about 5% in range, and still one quiet target in three under bearing errors"
date: 2026-11-29T21:00
tags: [write-up, spec-041]
---

Spec 041 took the best real-time segmenter we have measured, the cut control of spec 039, and
asked whether its false manoeuvres on targets that hold their course can be removed by classical
means without giving back its accuracy on targets that manoeuvre. Nothing was trained. By the
rule registered beforehand the hardened control is preferred to the unhardened one. The review
panel narrowed what that means: the cost is real, the remaining false rate under bearing errors
is not usable, and only one of the five measures the spec named was really tested.

<!-- truncate -->

## What was built and measured

The cut control runs the time-late search on the bearings up to the scored moment and reads its
last state. Its declaration walks a path of candidate histories, dropping a manoeuvre while
removal costs less than a margin in log evidence, with a prior probability that the target is
quiet. Spec 041 opened those two settings (`src/tma2/headroom/hard.py`; at the defaults it
equals the cut control exactly).

- **Development** on spent seed 321: a grid of seven margins, four quiet probabilities and six
  scan gates, read from one stored path per estimate. A rule written first chose the lowest
  false rate on held course under the primary condition among settings within 5% of the
  unhardened control's range error: margin 5, quiet probability 0.5, no gate (`cut-hard`).
- **Check** on spent seed 374: replicated.
- **Quoted run** on fresh seed 375, scored once (`experiments/20261129-hc/`): 500 manoeuvring
  engagements, clean and under the primary bearing-error condition; 297 held-course engagements
  under four conditions.

The trade rule: (a) the false rate on held course under the primary condition, paired, wholly
below the unhardened control's; and (b) the range error on manoeuvring targets not wholly above
1.05 times it, clean and primary.

## What the rule returned

| | cut control | hardened | |
|---|---|---|---|
| (a) held course, primary: engagements with a false manoeuvre | 0.623 | 0.320 [0.269, 0.374] | paired −0.303 [−0.350, −0.249] |
| (b) manoeuvring, range, hardened ÷ cut control | | 1.049 [1.023, 1.079] clean | 1.064 [1.031, 1.099] primary |

Both hold: **hardened preferred**, as forecast.

Clause (b) passing means a cost above 5% is not shown. It does not mean accuracy is kept: the
cost is separated from zero on both conditions, and a test of "under 5%" would fail on both. I
wrote a rule that puts the burden of proof on harm, and then selected the setting at the edge of
its line, which favours the setting whose cost estimate was most luckily low. The panel's
wording is the fair one: preferred by the registered rule, at a cost of about 5% on three seeds.

## Held course

Share of 297 held-course engagements with a false manoeuvre at any scored moment:

| | C″ | C, edited bearings | cut control | hardened |
|---|---|---|---|---|
| clean | 0.003 | 0.003 | 0.178 | 0.003 |
| outliers | 0.805 | 0.040 | 0.212 | 0.020 |
| correlated | 0.778 | 0.778 | 0.310 | 0.027 |
| primary (all kinds) | 0.949 | 0.788 | 0.623 | 0.320 |

The hardening removes the cut control's false manoeuvres on clean data and nearly all of them
under outliers or correlated errors alone. Under the primary condition one quiet target in three
still gets one. No scored system has a usable rate there.

After the panel, post hoc: on these quiet targets the hardened control's estimates are also
better than the unhardened one's, by 13% in range and 31% in course under the primary condition
(3% and 6% on clean data). Where the unhardened control declared a manoeuvre on a quiet target
its median error was 2.4 times in range and 6.2 times in course what it was elsewhere. Two
thirds of the hardened control's remaining false moments carry two or more manoeuvres: the
declaration walks its path greedily and can stop before "no manoeuvre" is ever considered.

## Manoeuvring targets

Range error against the solve told the true manoeuvre times (T0, an oracle, not a bound):

| | clean | primary |
|---|---|---|
| cut control | 1.125 | 1.309 |
| hardened | 1.181 | 1.392 |
| C, edited bearings, robust solve | 1.725 | 1.705 |
| C″-robust | 1.724 | 2.067 |

- The cost of hardening is a tail. Three quarters of engagements are unchanged on clean data
  and over half under the primary condition; about one in 25 is twice as bad.
- In course on clean data the cost is 8%; where the range bound is tight under the primary
  condition about 10% in range.
- Against the fine-tuned regressors of spec 037 the hardening turns "not separated on clean
  data" (1.08 [1.00, 1.17]) into "regressor better" in range (1.13 [1.04, 1.23]); under the
  primary condition the regressor is ahead by 1.48.
- C″-robust ÷ hardened is 1.46 clean and 1.50 primary on this seed, and 1.27 and 1.29 on seed
  374. Against C with edited bearings the lead under the primary condition is 1.22: about half
  is wild-bearing editing, as in spec 039.

## What the matching says, and does not

Matched one to one against 1,173 true changes, the hardened control misses 5.1% of detectable
changes on clean data (unhardened 4.9%) and 12.4% under the primary condition (9.7%); the
intervals overlap. My first record said the hardening "gives up weak changes". The panel showed
that the unhardened control was finding undetectable changes at the chance rate of the matching
(26% found, 29% by chance), so there was nothing to give up. The matching does not say what the
5% consists of.

## Other settings on this seed (post hoc)

After the panel I ran the whole development grid on seed 375, now spent, from one stored path
per estimate (`experiments/20261129-hc/posthoc-grid/`). These are new searches on other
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

## What the panel changed

Three reviewers approved with findings; every number reproduced and the rule's outcome stands.

- "Accuracy kept" became "a cost above 5% is not shown", with the cost stated.
- The regressors, C with edited bearings and the error on held-course targets were missing from
  the first record and are now in it.
- "Gives up weak changes" withdrawn, as above.
- The recommendation. I had leaned towards the hardened control as a real-time candidate. It is
  the least bad of the systems scored on quiet targets under bearing errors, not a candidate.

## What was not done

- Of the five measures the spec named, only the margin and the quiet probability were tested.
  The scan gate was tried at fixed thresholds from the primary-condition null, so it cost 9% on
  clean data while giving the lowest false rate of all (0.04 on seed 321); the short-window
  check was a global veto, not a check at the declared manoeuvre; editing and the effective
  bearing sd were never switched.
- The cost of an estimate was not measured in the quoted run (about 20 s on shared runners in
  development). The warm start from the previous scored moment is a different estimator whose
  difference from the full search changed sign between seeds (1.077 on 374, 0.981 here).
- A quiet probability of 0.5 says half of targets never manoeuvre. That is knowledge of this
  evaluation's design, not of Annex B.
- One generator, one family of bearing errors, and a control developed on both. Bearings lost
  in ownship's turns are not simulated.

## What next

For the owner to decide. Nothing is carried and C″ stands. The panel's order:

1. A gate on the whole history whose threshold follows the estimated bearing-error condition,
   and a declaration that always considers "no manoeuvre", registered with a line on the
   clean-data cost that harm must stay under, not merely fail to exceed.
2. The joined-leg splitter as its own spec.
3. Stop here: the real-time track has a preferred classical control with known faults.

Records: `experiments/20261129-hc-dev/`, `-hc-check/`, `-hc-decision/`, `-hc/` (the quoted
record, the panel's reviews and the supplement). The illustrated companion is the
[slides post](/blog/2026/11/29/harden-cut-control-slides); the plan was in the
[kickoff](/blog/2026/11/29/harden-cut-control-kickoff).
