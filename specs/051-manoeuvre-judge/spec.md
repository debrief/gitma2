# Spec 051: a learned judge of manoeuvres on top of the classical control

**Owner**: 2026-12-04, "yes - please try option 1" (a model that judges whether a manoeuvre
happened and leaves the track to the classical fit; under 5 dollars if a judge is trained).
**SRD**: §1 (a learned component with explicit geometry), §5 (registered before its result).
**Kind**: a registered study, not a gate. Time-late mode.

## Why

Three learned estimators asked to output the track (specs 012, 016, 050) sit behind the
classical control where the bearings fix the answer. The control's own unsolved weakness is
declaration under mixed bearing errors: at any evidence margin it gives a false manoeuvre to a
fifth or more of quiet targets when the errors are correlated, biased, carry wild bearings and
the stated sd is wrong (spec 042; research note 16's follow-on B).

Step 0 (`experiments/20261204-judge-step0/`, spent seed 341, nothing trained): the manoeuvre
probability of models already trained, used to cap what the control declares, moves the
control's trade-off curve under those errors (9% of quiet periods against 27% at matched
misses) and sits on it on clean data. A lead, not a result.

## Requirements

- **FR-001** The rule: the control (`ctl`'s pipeline, margin 1) declares; the model's count of
  manoeuvre-probability runs above a threshold caps the number of manoeuvres; the declared
  history is the control's own path entry within the cap. The track is the control's arc fit.
  The model reads bearings, ownship and the stated sd only.
- **FR-002** Registered before any fresh period is generated: the model (spec 050's stage 1b
  weights), the threshold (0.3), the estimands and the rule
  (`configs/judge/protocol.json`, `experiments/20261204-judge-decision/`).
- **FR-003** Fresh seed 392, fresh searches on CI, scored once: quiet and Annex B periods,
  clean, bearing sd not told, correlated (quiet only) and all four errors.
- **FR-004** Beside the rule: the control at every margin, note 16's null rule, the cap at
  other thresholds, spec 016's first model as a second judge.
- **FR-005** A judge trained for the job (bias and an untold sd in its mix; the owner's 5
  dollars) only if the registered reading holds; and before any claim of learning, the
  classical rule the model might be is looked for and registered as a control.

## What would make us stop

The registered gain not shown on fresh periods: option 1 stops and nothing is spent.

## Not in scope

A new track estimator; real-time; changing `ctl` (it stays the standing system whatever this
shows, until a panel has read a result).
