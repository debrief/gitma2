---
title: "Kickoff: a learned judge of manoeuvres on top of the classical control"
date: 2026-12-04T19:30
tags: [kickoff, spec-051]
---

Three learned models asked to output the target's track have ended behind the classical control.
This task gives a learned model a different job: to say whether a manoeuvre happened, and leave
the track to the classical fit. Spec: `specs/051-manoeuvre-judge/`. The owner asked for it on
4 December.

<!-- truncate -->

## Where we are

- The standing time-late control `ctl` is the best system on every split scored so far. The
  direct regressor (spec 012), the whole-period model (spec 016) and the refining model (spec
  050) are behind it where the bearings fix the answer.
- The control has one weakness nothing classical has repaired. Under mixed bearing errors
  (correlated, a slow bias, wild bearings and a stated accuracy that is wrong) it gives a false
  manoeuvre to a fifth or more of quiet targets at any setting of its evidence margin (spec 042;
  research note 16).
- A free check on used data (`experiments/20261204-judge-step0/`): the manoeuvre probability of
  models already trained, used to veto manoeuvres the control declares, takes that figure from
  27% to 9% of quiet periods at the same number of missed manoeuvres, and halves the manoeuvres
  invented on manoeuvring targets. On clean data it changes nothing.

## Where this task moves to

- The rule and its threshold are fixed and registered
  (`experiments/20261204-judge-decision/`) before any fresh period exists.
- Fresh seed 392, fresh searches on CI, scored once: 300 quiet and 400 manoeuvring periods a
  condition.
- The rule holds if, under all four errors, the capped control gives fewer false manoeuvres
  and invents fewer than the control at matched misses, at a range cost bounded under 5%.
- Only if it holds: look for the classical rule the model might be, and train a judge for the
  job with the bias and the untold accuracy in its training mix (under 5 dollars).

## Risks and what would make us stop

- The threshold was read on the periods that showed the gain; the fresh figure will be smaller.
- Part of the gain on quiet targets is the model knowing how often targets are quiet.
- If the registered gain is not shown, the task stops and nothing is spent.

## How progress will be shown

The trade-off curve (quiet periods given a manoeuvre against manoeuvres missed) for the control
at every margin and for the capped control, one panel a condition; and the per-period range
ratio.

## 2026-12-05: the free check read "harm", and the owner chose to train a judge anyway

On fresh seed 392 the cap did what the lead said under mixed bearing errors (quiet periods given
a manoeuvre 0.080 against 0.307 for the control at matched misses) but cost range accuracy on
clean data (0.929 [0.886, 0.973]): by the registered rule, harm, and the task was to stop. The
owner chose "Train a judge for the job (about $5)", a departure from that rule and recorded as
one. The second registration (`experiments/20261205-judge2-decision/`) fine-tunes the stage 1b
model for its manoeuvre output on the errors it had not met, chooses each model's threshold by
rule on a validation seed, and scores once on a fresh test seed against the control at matched
misses, the null rule at matched misses, and the untrained model. The clean-data cost line
(within 5%) stays; the forecast is about even odds that the trained judge passes it.
