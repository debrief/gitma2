---
title: "What a better steady-leg detector has to deliver: fewer false transitions under bearing errors, and the changes C″ could have found"
date: 2026-11-29T15:00
tags: [write-up, spec-040]
---

Spec 040 ran the owner's work order: three measurements on repository data to say where the gap
between our real-time segmenter and a solve told the true manoeuvre times lies, before anyone
builds a new detector. Nothing was trained and no detector was built. Of the five hypotheses
from the stand-alone investigation, one holds, one is revised, one is undecided and two fail.
One of the two failed in my first record for the wrong reason: a sign error of mine, which the
review panel found.

<!-- truncate -->

## What was measured

All on fresh seed 374, scored once, with the estimands and rules fixed beforehand
(`experiments/20261129-headroom-decision/`). A rule fires only when its 95% interval lies wholly
beyond its line.

- **E1, omission cost.** For each of 1,185 true target changes in 500 engagements: how much the
  solve's cost rises when that change is left out of the true structure, using only the bearings
  up to the scored moment. A change is called detectable when the rise is at least 25 in units
  of the bearing variance (115 under the primary bearing-error condition). This is joined to
  whether C″, C with wild bearings edited out, and the cut control of spec 039 had declared it.
- **E2, the null of a split test.** A scan for one split on targets that hold their course, 300
  engagements under each of six bearing-error conditions, over the whole history and over the
  last 40, 20 and 12 minutes. It turns a threshold into a false-alarm rate. Beside it, how often
  the scored systems declare a transition on the same quiet targets.
- **E3, what the solve needs.** The solve told the true structure (T0, an oracle), and the same
  solve with that structure shifted in time, given other transition lengths, jittered, stripped
  of its undetectable changes, or given limits on speed and initial range.

## What the rules returned

| | Hypothesis | Outcome | Figure |
|---|---|---|---|
| H1 | Most of C″'s missed changes are undetectable | Undecided | 0.627 [0.581, 0.670] of its misses are under the threshold; the line is two thirds |
| H2 | 25 is safe on white noise and far too low under bearing errors; a short window removes bias | Holds | 95th percentile of the null: 10 clean, 57 correlated, 113 primary; bias 60 on the whole history, 8 on 12 minutes |
| H3 | The estimate is very sensitive to transition timing and length | Revised | a minute costs 8%, two minutes 35 to 50%, four minutes late 2.3 times; length is free up to two minutes |
| H4 | Limits on speed and initial range improve the told-truth solve | Not tested by the quoted run; corrected afterwards: no gain | 1.03 clean, 0.97 primary |
| H5 | Undetectable changes can be left out at little cost | Rejected on this seed | 1.206 [1.151, 1.266] |

"Holds" and "revised" are my judgements. "Undecided" and "rejected" are the rules' outputs.

## Reading them

**H1 is undecided, and softer than the headline number.** C″ misses 36% of changes on clean
data. By the registered reading 63% of those misses are under the threshold at the scored row.
But that reading mixes "not yet" with "never": 98 of the 432 misses were still in progress or
under five minutes old. Setting those aside the share is 54%, and on the whole window 46%. It
also runs from 43% to 71% as the threshold goes from 10 to 50. What is firm is the other side:
C″ misses 18% of the changes that are detectable at the row, where the cut control misses 7%.

**H2 holds.** On white noise no held-course engagement exceeds 25. Under the primary condition
68% do, even with wild bearings edited out. Editing removes the outliers' part almost entirely
(53 to 12), and a 12-minute window removes the bias part (60 to 8) and about two thirds of the
correlated part (57 to 21). The scored systems show the same thing from the other side: on
held-course targets C″ declares a false transition on 1% of engagements with clean bearings and
94% under the primary condition. The cut control declares on 15% and 62%.

**H3 is milder than the stand-alone note said.** The note had the true structure declared two
minutes late at 3.5 times the error. Here it is 1.35 (1.14 under the primary condition). Within
a minute the cost is 8%, and jitter of a minute costs 9%. Transition length does not matter up
to two minutes. A uniform shift is not what a real detector does, and the solve fits a chord
across each transition, which absorbs some timing error; so this is a property of this solve.

**H4 was not tested by the quoted run.** I had added the limits as penalty rows, and the
derivative on the lower limit had the wrong sign. Once an iterate fell under a floor the solver
pushed it further under. The symptoms looked like a stiff penalty trapping the solve, and I
recorded that diagnosis in the decision record. A reviewer checked the derivative against
automatic differentiation and found the error. With the sign corrected and both floors tested,
the limits change nothing that matters: 1.03 [1.01, 1.06] on clean data, 0.97 [0.94, 1.01] under
the primary condition. That re-run is on the spent seed, after the fact.

**H5 fails, as a tail.** Leaving out every change under the threshold costs 21% on average,
nothing in the typical engagement, and doubles the error in 13%. Development on another seed
gave 1.135, straddling the line. And the cut control omits most weak changes yet is no worse, so
this is no floor for a detector.

## Where C″'s gap sits

C″ with the robust solve is 1.71 times T0 on clean data and 1.98 under the primary condition. My
first summary said the detectable misses were where that gap "mostly sits". No table showed it.
Two checks made after the panel, both post hoc:

| | clean | primary |
|---|---|---|
| T0 without the detectable changes C″ missed | 1.34 | 1.24 |
| T0 without every change C″ missed | 1.53 | 1.34 |
| Share of the log gap C″'s misses reproduce (detectable; all) | 0.54; 0.79 | 0.31; 0.43 |
| C″ ÷ T0 where C″ found every change begun | 1.29 | 1.90 |

On clean data misses are about four fifths of the gap and the detectable ones more than half.
Under bearing errors misses are under half: C″ is at 1.9 even where it found everything, because
it is also declaring transitions that are not there.

## What the panel changed

Three reviewers approved with findings. Every number reproduced and the rule outputs stand. What
they changed:

- H4's outcome withdrawn, as above.
- "Leaning yes" on H1 removed: the point estimate is below the line.
- Two of my conclusions withdrawn. "A detector that declares only what it can prove sits at 1.2
  at best" is contradicted by the cut control. "A stated false-alarm rate needs an error model"
  is contradicted by E2's own rule: a threshold of 180 on edited bearings gives a 1% first-split
  rate. That costs about half the changes, and whether an error model does better was not tested.
- The primary-condition figures in E1 are weaker than the clean ones: the threshold comes from
  the edited scan while the costs are on unedited bearings, and with three false transitions a
  row, C″ "finds" some changes by chance.
- The recommendation. I had proposed going straight to the joined-leg splitter. The evidence
  does not single it out.

## What was not done

One-at-a-time omission of weak changes; the scan's power on short windows and its null when run
at every row; one-to-one matching of declared and true transitions; C″'s transitions with the
true times substituted, which would isolate timing. Every reference is an oracle told the true
times, not a bound. One generator, one family of bearing errors.

## What next

Recommended, for the owner to decide: harden the cut control on held course. It is the best
real-time segmenter we have measured (1.17 times T0 on clean data, 1.33 under the primary
condition), and its faults are now specific: false declarations on quiet targets and 13 seconds
an estimate. The alternatives are the joined-leg splitter as its own spec, or stopping here.

Records: `experiments/20261129-headroom-e1/`, `-e2/`, `-e3/`, `-summary/` (the one page for the
owner and the panel's reviews). The illustrated companion is the
[slides post](/blog/2026/11/29/steady-leg-headroom-slides).
