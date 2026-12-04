---
title: "Kickoff: a learned model that checks its own track against the bearings"
date: 2026-12-03T20:00
tags: [kickoff, spec-050]
---

The project set out to train a model on large volumes of simulated tracks, and no learned model
has yet been carried. This task tries the one arrangement not yet tested: the bearing geometry
inside the model, trained through. Spec: `specs/050-refining-model/`; the reasoning is research
note 17. The owner approved a free check and a first stage of about $6 on 3 December.

<!-- truncate -->

## Where we are

- Spec 016's whole-period model lost to the classical control `ctl` by about 20% as registered.
  Its own track is about 2.8 times behind `ctl` where the geometry fixes the answer (0.62 of
  `ctl` on held-course targets) and level with it on busier targets, where `ctl` is weakest.
- More data does not close that: the error fell as data to the power −0.3.
- Every earlier remedy passed the model's answer to a classical solve afterwards.
- `ctl` stands as the time-late system. Nothing learned is carried.

## Where this task moves to

- After a first pass the model is shown, for its current track, the bearing residuals that track
  implies when carried in a straight line to earlier and later moments, and corrects itself;
  three further passes, every pass trained.
- **Stage 0, done, free**: on stored errors of spent seed 341, the model's own rows where the
  bound is not tight and `ctl`'s where it is give 1.17 to 1.22 over `ctl` on busier targets
  (line: 5%), 1.12 with correlated errors, nothing on Annex B. An oracle's choice, so a size of
  prize and not a system.
- **Stage 1, about $6**: the refining model and a twin without the geometry, on held-course and
  Annex B periods. Stop unless `ctl` ÷ model reaches 0.80 on held-course periods.
- **Stage 2, not approved**: three seeds on the full mix, registered, scored once.
- Risks: the passes may not buy precision; the gain on busier targets may be the simulator's
  prior, known to the model and not to `ctl`; a winning network could not be carried without a
  constitution amendment.

## How progress will be shown

- A chart of `ctl` ÷ model on held-course periods: spec 016's model, each pass of the twin and of
  the refining model.
- Range efficiency on tight rows for the same systems.
- Data: spent seed 341, splits `quiet` and `man2` of `experiments/20261114-tl4/`.

## Updates

**4 December 2026, stage 1.** Two models trained on Modal for 14,000 updates each (3.6 million
simulated periods, 6.16 dollars by the ledger, with the pilot). On the held-course periods of spent seed 341
the refining model's own track is at 0.88 [0.77, 0.99] of the control in range, against a stop
line of 0.80; its twin, the same network shown zeros in place of the geometry, is at 0.41, and
spec 016's model was at 0.62 with three and a half times the data. Each pass helps: 0.46,
0.75, 0.85, 0.88. It is still behind the control, twice as bad in 17% of held-course periods
and 33% of Annex B's, on one training seed and periods already looked at. Whether the gain
survives the full mix and the busier targets is what a second stage would test; that is the
owner's decision. Record: `experiments/20261204-rf-stage1/`.

**4 December 2026, stage 1b.** The owner approved one seed of the refining model on spec 016's
full training mix (bearing errors and randomised target statistics included). The run stopped
at its time limit after 7.6 million periods (6.53 dollars; 12.69 this month). On spent seed
341, control ÷ model in range is 0.83 on held course, 0.85 on Annex B and 1.10 [0.99, 1.23] on
the shifted split, ahead of spec 016's model on all nine splits with six tenths of its data.
The reading fixed beforehand comes out mixed: on the shifted split the model's course and
speed are behind the control (0.86 and 0.84), its range figure is 0.74 where the bound is
tight, and 1.10 is no more than a search told the split's own prior obtains. The model beats
the control on no split. Record: `experiments/20261204-rf-stage1b/`.
