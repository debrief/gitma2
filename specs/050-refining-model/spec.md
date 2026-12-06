# Spec 050: a whole-period model that refines its track against the bearing geometry

**Status**: stage 0 done; stage 1 in progress. **Owner**: go-ahead on 2026-12-03 (decision card:
"Free check, then stage 1 (about $6)"). Stage 2 is not approved. **SRD**: §1 (the project's
question: a learned component with explicit bearing geometry), §5 (time-late, study L's row).
**Source**: research note 17 (`docs/research/17-ml-experiment-proposal.md`).

## Why

Spec 016's learned whole-period track is about 2.8 times behind `ctl` where the bound is tight
(held course: 0.62 of `ctl`) and level with it on busier targets, where `ctl` is weakest
(`experiments/20261114-tl4/`). Its error fell as data to the power −0.3, so scale alone does not
close the gap. Every earlier remedy gave the model's output to a classical solve afterwards. This
spec puts the geometry inside the model: after a first pass, further passes are shown what the
current estimate implies against the measured bearings and correct it, trained end to end.

## User stories

1. **(P1) The prize is sized before money is spent.** From spec 016's stored errors on spent
   seed 341, fuse the model's own track with `ctl` by an oracle choice on the bound.
   *Acceptance*: `experiments/20261203-rf-stage0/`; stop if the gain on the shifted split is
   under 5%.
2. **(P1) Precision is tested cheaply.** Two models of the same size, data and budget, with and
   without the geometry in their later passes, trained on held-course and Annex B periods.
   *Acceptance*: `ctl` ÷ model in range on seed 341's held-course periods, against 0.62 for
   spec 016's model. **Stop unless the refining model reaches 0.80.**
3. **(P2, not approved) The registered comparison.** Three seeds on the full mix, scored once
   on fresh seeds against `ctl`, the search under the split's own prior, spec 016's model and a
   fusion of that model with `ctl`. Needs the owner's go-ahead and its own registration.

## Requirements

- **FR-001** The refining model is `regress.model.Regressor` with `passes` > 1: the first pass is
  spec 016's model; each later pass adds a correction to the mean and the manoeuvre logit. Old
  configurations keep their JSON and digests.
- **FR-002** What a later pass is shown (`regress/refine.py`) is computed from the model's own
  inputs and its current estimate only: bearing residuals in units of the stated sd of the
  estimate carried in a straight line to tokens 1, 4, 16 and 64 tokens either side, and the
  consistency of the carried range with the range stated there. No truth is read.
- **FR-003** The control is the same model with those features set to zero (`geometry: false`):
  same passes, parameters, stream and updates. A difference between the two is the geometry's.
- **FR-004** Every pass is trained (later passes weighted more); a pass's input estimate is
  detached. The geometry and the running estimate are float32 under mixed precision.
- **FR-005** Stage 1 trains on `configs/regress/rf-mix-stage1.json` (Annex B 0.6, held course
  0.4, independent Gaussian errors), stream seed 390.
- **FR-006** Stage 1 is read on spent seed 341 (`quiet` and `man2` splits of spec 016's test
  record) against the stored errors of `ctl-d1-q0.01`, by the study's paired per-period ratio.
  The reading reproduces the stored errors of `learned-s1` before it is trusted. It is a
  development reading, never a registered result.
- **FR-007** The stop rule and what is reported are fixed in `configs/rf/stage1.json` before
  either model is trained.
- **FR-008** Spending: the ledger counts December's runs against $8 (the approved "about $6" and
  a pilot). No stage 2 run without a new approval.

## Success criteria

- **SC-001** Stage 0 clears 5% on the shifted split (done: 1.17 to 1.22).
- **SC-002** Stage 1: refining model, `ctl` ÷ model on held-course periods ≥ 0.80 (point), with
  the twin's figure, the first pass's figure, the share of periods twice as bad and the tight-row
  efficiency beside it.
- **SC-003** Stage 2's criteria are note 17's S1 to S3 and are registered with stage 2.

## What would make us stop

Stage 1 under 0.80; or the twin equal to the refining model (then the passes, not the geometry,
did whatever was done, and the claim changes); or a pilot that puts the two runs over the cap.

## Out of scope

Carrying a network's own track (the constitution's physics-layer rule: the owner's amendment);
ONNX export of the refining model; real tracks (spec 049's data are stage 2's held-out split).

## Deviation from note 17, recorded

The note's arm A was spec 016's model retrained in float32. Stage 1's control is instead the
refining model's twin without geometry, in the same mixed precision: a T4 in full float32 would
have cost as much as both arms, the refining passes keep their arithmetic in float32 by
construction, and the twin isolates the geometry, which the note's arm did not. Spec 016's own
figure (0.62) stands as the one-pass reference.
