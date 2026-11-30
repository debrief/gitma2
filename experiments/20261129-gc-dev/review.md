# Spec 042, first development step: review (two reviewers)

Both approved with findings. The full reviews are in [panel/](panel/).

## Reviewer 1: reproduction

Every number reproduces: a re-run gives a byte-identical `tables.md`; an independent
re-implementation (own walk, gate, last look, pooling and ratios) matches every false rate and
cost checked; `follow.declare` agrees with `hard.declare` on all 91,032 stored row and setting
pairs; the three held-course engagements a seed with a target change are excluded consistently;
the seed 321 ownship positions taken from a regenerated pack agree with the records' truth. The
stop rule fires under every wording of it.

Findings, all on my wording (taken into the README): the "told the condition" sentence was
false in three cells; "no worse than the hardened control anywhere" was false by one engagement
under slow bias and in course under the primary condition; "buys nothing" overstated; the 0.04
attributed to the wild-bearing flag belongs to the either-flag row; "5 to 20 minutes of
bearings" was wrong; only one of the rule's two additions changed the answer; the stop rule had
three wordings; "17 of 216" counts the cut control; the selected setting sits at the edge of
the line; "cheaper than the hardened control" does not hold under slow bias. One code nit
(a misspelt setting silently gave the cut control) is fixed.

## Reviewer 2: method and inference

**Major 1: the cause I gave was wrong.** Under the two mixes the gate fails on the untold
bearing sd, not on the slow bias. Both mixes draw the true sd log-uniformly up to 1.5 times the
stated one; no document of the spec named it and no condition isolated it. By true sd over
stated sd the hardened control's false rate under the primary condition runs from 0.02 to 0.88
and the selected gate's from 0.00 to 0.92; where the stated sd is about right the mix's null is
the same as correlation alone. 98% of the selected gate's false moments are on rows where the
correlation estimate read under 0.2, because that estimate fixes the total variance. A crude
scale statistic the reviewer tried as a flag gave 0.064 false under the primary condition
(hardened 0.301) for 1.034 on clean data, post hoc.

**Major 2: the stop was rule-correct and the decision rule was defective.** The either-flag
setting would probably have passed the spec's decision rule on a fresh seed while leaving 0.19
false without outliers and costing 13% with outliers alone. The stop prevented a hollow pass;
the record now says so, and the second step's decision rule reads both mixes.

Moderate and minor: the selected setting's edge over the hardened control is thin and not
separated on seed 321; it is worse in error under slow bias; the "told" table is not a ceiling;
statements about the correlation estimate were wrong; course, speed, the tail and the spec's
unrun readings were missing. All taken into the README.

## What I did with it

- Corrected the README and withdrew research R2's sentence about the slow bias.
- Added the condition `sigma-central` (an untold sd alone) and ran paths for it on seed 375.
- Wrote `configs/gc/protocol-2.json` before evaluating any of its settings, with slow bias alone
  named beforehand as what it will not fix. Its first definition of the estimate (a joint fit)
  failed a synthetic unit check and was replaced, dated, before any evaluation.
- Seed 376 stays unspent until a setting passes the stop rule.

## Lesson

The fourth time an explanation of mine was recorded untested (specs 010, 012, 040, and here).
Before naming a cause inside a mix, list every component of the mix and tabulate the result by
each one's realised value.
