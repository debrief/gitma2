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
