---
title: "A classical system told how targets manoeuvre: better than C″ in range, and the regressor question still open"
date: 2026-11-29T10:00
tags: [write-up, spec-039]
---

Spec 039 set out to build the control two earlier studies lacked: a classical estimator told
what the learned regressor is told. It built two. One, a read-out weighted by the simulator's
range and speed distributions, turned out to be a poor instrument and decides nothing. The
other, our time-late control cut off at the present moment, is clearly better than the standing
real-time system in range. The review panel accepted every number and narrowed most of what I
first wrote about them. This post reports both.

<!-- truncate -->

## What was done

- **A range and speed read-out.** For a given leg structure it profiles the robust solve's cost
  over the target's range, weights the profile by the generator's own distribution of range and
  its limits on speed, and reports the posterior median. It was run on the true manoeuvre times
  and on C″'s segmentation.
- **The cut control.** The time-late control of specs 013 to 018 edits wild bearings, searches
  over manoeuvre histories under a prior on how targets manoeuvre, and fits arcs. Here it is run
  on the bearings up to the scored moment and read at its last instant, which makes it a causal
  estimator. It takes about 13 seconds an estimate.
- **The test**: fresh seed 373, 500 engagements on each of six split and condition pairs
  (in distribution, busier targets, far initial ranges; clean bearings and the primary
  mismatch), scored once after the readings were registered. Nothing trained; no GPU.

"C″-robust" is the standing system with the robust final solve. Ratios are paired per
engagement, first ÷ second, so above 1 the second is better.

## The registered readings

| | Reading | Test | Outcome |
|---|---|---|---|
| K1 | cut control ÷ regressor, range, clean | 1.08 [0.99, 1.18] | not separated |
| K1 | the same, primary mismatch | 1.49 [1.37, 1.62] | regressor better |
| K2 | share of the gap from C″-robust to the regressor that the cut control closes, clean | 0.82 [0.64, 1.03] | most |
| K2 | the same, primary mismatch | 0.47 [0.36, 0.57] | between |
| K3 | C″-robust ÷ cut control, six pairs | 1.19 to 1.42 in range | better than C″-robust on all six |
| Q1 | share of the regressor's loose-bound advantage removed by the range and speed read-out | 0.10 and 0.30, intervals spanning zero | between |
| Q2 | share of the gap closed by that read-out behind C″'s segmentation | 0.15 clean, −0.03 mismatch | between, little |

![Each system against C″-robust in range](/img/2026-11-29-prior-informed-control/systems.svg)

## What the panel made of it

Three reviewers recomputed everything from the per-row errors and all three approved with
findings (`experiments/20261129-pic/review.md`).

**"Level with the regressor" is a cancellation.** On clean bearings the cut control wins where
the bearings determine range tightly (0.80) and loses where they do not (1.39). Against a solve
told the true manoeuvre times it is about 10% worse in every third. So it behaves as a slightly
worse told-truth solve. It does not reproduce the regressor's advantage where the bound is
loose, and that advantage is the part that looks like prior knowledge.

![The cut control against the regressor, and the read-out against the plain solve, by how tight the bound is](/img/2026-11-29-prior-informed-control/by-bound.svg)

**The question the spec asked is not answered.** Closing most of the gap from C″ to the
regressor shows that the cut control repairs C″'s leg structure. Spec 037's panel already knew
the structure was the factor. Whether the regressor's remaining edge is prior knowledge is
still open.

**The gain over C″ is real in range, and it is C″'s failures being repaired.** It is broad, not
a tail: the median engagement is 1.1 to 1.3 times better. But where C″-robust is already close
to the told-truth solve, the cut control is level or worse. In course and speed it is level on
busier targets under mismatch.

**Under mismatch, about half of the gain is wild-bearing editing.** C with wild bearings edited
out, which spec 038 found to be free, was scored in the same runs and I left it out of the first
record. Against it the cut control is 1.18 better in distribution and not separated on busier
targets.

**The cut control is not a neutral test of "classical methods told the priors".** It was built
and tuned on this simulator over six specs. Its editing rule was designed for this error family.
The busier-target split lies inside the broadened prior it was given, which was added in spec
016 because of that very split.

**The range and speed read-out tests itself, not the hypothesis.** Its intervals contain zero
and both registered lines. It costs accuracy where the bearings are most informative, and on
development data it did so with no prior at all. A sound posterior read-out cannot do that.
One reviewer found a likely cause: the profile omits two terms that the solve itself minimises.
A stand-alone investigation's claim that hard limits on speed and initial range help a
told-truth solve is neither contradicted nor tested here.

![Each system against C″-robust on the six pairs](/img/2026-11-29-prior-informed-control/by-split.svg)

## What may be said

- A classical causal system that searches over manoeuvre histories is 1.2 to 1.4 times better
  than C″-robust in range on these rows, by repairing C″'s failures.
- On clean in-distribution bearings its pooled range error equals the regressor's, as a win
  where the bound is tight and a loss where it is loose. It is better in speed.
- Under bearing errors the regressor is 1.5 ahead of it.

What may not be said: that the regressor's gain is or is not prior knowledge; that a range and
speed prior does not help; that the cut control should replace C″. There were no held-course
targets in the test, and the time-late search is known to invent manoeuvres on them.

## What was not done

The three differences between the cut control and C″ (segmenter, arc model, prior) were not
separated. Seconds per estimate were not re-measured. Declared manoeuvres were not compared
with true ones. The read-out's promised tight-posterior test was not written. No track plots.

## What follows

The panel's order, for the owner to choose from:

1. **Three separating controls on spent seed 373, on CPU**: the cut control's declared history
   handed to the chord solve; C″'s transitions refitted with the arc model; the cut search under
   a flat prior. With them, held-course prefixes and the false-declaration rate.
2. **Spec 040**, which the owner has already commissioned, changed in four ways: the cut control
   and C with edited bearings carried as systems beside C″; hard limits on speed and initial
   range put inside the told-truth solve by constraint; held-course rows for the cut control;
   and the broadened prior named wherever "the same prior" is required.
3. Only then, the cut control as a real-time candidate, registered on a fresh seed with a split
   outside its prior.

The illustrated companion is the [slides post](/blog/2026/11/29/prior-informed-control-slides).
