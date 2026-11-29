# Spec 040, steady-leg headroom: one page for the owner

Fresh seed 374, scored once; rules fixed beforehand (`../20261129-headroom-decision/`); outcomes
by `scripts/research/sl_rules.py` in [rules.json](rules.json). No detector built; C unchanged.
Three reviewers approved with findings ([review.md](review.md)); this page is as they left it.
Post-hoc work after the panel, on the then-spent seed, is in [supplement.md](supplement.md) and
[supplement-run/](supplement-run/tables.md) and is marked as such below.

| | Hypothesis | Outcome | Figure |
|---|---|---|---|
| H1 | Most of C″'s missed changes are undetectable | **Undecided** by the rule | 0.627 [0.581, 0.670] of its misses are under 25 at the scored row (line: 2/3); 0.54 once changes under 5 minutes old are set aside; 0.43 to 0.71 by threshold |
| H2 | 25 σ² is conservative on white noise and far too low under mismatch; a short window removes bias | **Holds** | 95th percentile 10 clean, 57 correlated, 113 primary; bias 60 → 8 at 12 minutes |
| H3 | Very sensitive to knot timing and transition length | **Revised**: timing beyond a minute, not length | clean ±60 s 1.08, ±120 s 1.35 to 1.50, +240 s 2.3; primary 1.04, 1.14 to 1.20, 1.55; length free up to 2 minutes |
| H4 | Speed and range limits improve the told-truth solve | **Not tested by the quoted run** (a sign error in the penalty, found by the panel). Corrected, post hoc: **no gain** | 1.03 [1.01, 1.06] clean, 0.97 [0.94, 1.01] primary |
| H5 | Undetectable changes can be left out at little cost | **Rejected** by the rule on this seed (development straddled the line) | 1.206 [1.151, 1.266]; median engagement 1.00, twice as bad in 13% |

"Holds" and "revised" are judgements; "undecided" and "rejected" are the registered rules' outputs.

## Where C″'s gap to the told-truth solve sits (post hoc)

C″-robust is 1.71 × the told-truth solve on clean data and 1.98 under the primary condition.

| | clean | primary |
|---|---|---|
| Told-truth solve without the detectable changes C″ missed | 1.34 [1.25, 1.43] | 1.24 [1.17, 1.31] |
| Told-truth solve without every change C″ missed | 1.53 [1.42, 1.66] | 1.34 [1.25, 1.44] |
| Share of the log gap that C″'s misses reproduce (detectable; all) | 0.54; 0.79 | 0.31; 0.43 |
| Engagements where C″ missed a detectable change: share; C″ ÷ told-truth; share of the summed log gap | 0.30; 2.84; 0.58 | 0.32; 2.56; 0.43 |
| C″ ÷ told-truth where it found every change begun | 1.29 | 1.90 |

On clean data misses are most of the gap, and the detectable ones more than half of it. Under
the primary condition misses are under half: C″ is 1.9 × the told-truth solve even where it
found every change, and on held course it declares three false transitions a row.

## What a better real-time segmenter has to deliver

1. **On clean data: find the detectable changes C″ misses.** C″ misses 18% of them at the scored
   row; the cut control 7%. Worth at most a factor of about 1.3 of the 1.7.
2. **Under bearing errors: stop the false transitions first.** C″ declares on 94% of held-course
   engagements (C with edited bearings 85%, the cut control 62%; clean: 1%, 1%, 15%). Editing
   wild bearings and a higher threshold give the scan a stated first-split rate (1% at 180), at
   the price of about half the changes; whether an error model does better is untested.
3. **Place a transition within about a minute; do not estimate its length.** Jitter of a minute
   costs 9% (clean), 5% (primary).
4. **Weak changes: hard omission of all of them costs 21% as a tail**, nothing in the typical
   engagement. The cut control omits most of them and is no worse, so this is no floor.

Limits on speed and initial range inside the solve: no gain once computed correctly.

## Recommended next step (changed by the panel)

The evidence does not single out the joined-leg splitter (E4). It favours **the cut control as
the real-time segmenter candidate**: 1.17 × told-truth clean and 1.33 primary against C″-robust's
1.71 and 1.98, level with told-truth where C″ found every change (1.00) on clean data. Its open
problems are false declarations on held course (15% clean, 62% primary) and cost (13 s an
estimate). Recommended: **a spec that hardens the cut control on held course** (declaration
margin, edited bearings and an effective sd as in spec 016's `ctl`, read by false declarations
and by error against C″ and told-truth), with E4 as the alternative if the owner prefers a fresh
detector, and "stop here" as the third option.

Limits of everything above: one generator, its error family; every reference is an oracle told
true times, not a bound; "detectable" is a single-omission cost with the other changes told.
