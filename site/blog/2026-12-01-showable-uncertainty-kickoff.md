---
title: "Kickoff: an uncertainty the time-late control can show"
date: 2026-12-01
tags: [kickoff, spec-046]
---

Step (c) of the owner's time-late programme. `ctl` states a track and a history of manoeuvres
but not how far to trust them. This task gives it two statements: a 90% interval for range,
course and speed at every moment, and the probability that its declared history is right, both
calibrated classically on spent seeds and tested on fresh ones, slice by slice.

<!-- truncate -->

## Where we are

- Steps (a) and (b) closed at development ([ctl v2](./2026-12-01-ctl-v2-slides.md),
  [bearing-error likelihoods](./2026-12-01-robust-likelihood-slides.md)): `ctl` stands
  unchanged. A learned proposer gave speed, not accuracy; GPU spend held.
- Earlier attempts: Gate T's candidate probabilities were calibrated on Annex B data and badly
  overconfident on busier targets; spec 018's range spread needed a factor that did not transfer
  between seeds; Gates 3 and 4 showed one temperature beating a learned head and average
  coverage hiding failure on unsettled rows.

## Where this task moves to

- SRD §1 (an estimate with its uncertainty); `specs/046-showable-uncertainty/`.
- Acceptance: 90% range coverage within [0.85, 0.95] pooled and by slice (thirds of the bound,
  agreeing or disputed candidates) on Annex B data; better interval score than a constant width;
  history probabilities with a calibration slope containing 1; mismatch splits reported, not
  judged.
- Plan: (1) store each candidate's Laplace sds and the path's evidences in a runner beside `ctl`;
  (2) fit two scale factors per quantity and one temperature on spent seeds; (3) check on a
  second spent seed by slice; (4) register and run validation seed 380 and test seed 381;
  (5) panel and write-up.
- Risks: a within/between split may still fail where the mixture is confident (spec 018's
  failure); the stop is a development check that misses the band on a slice by more than its
  interval.

## How progress will be shown

- Coverage and median normalised squared error by slice, against the uninflated and
  constant-width controls; a reliability diagram for history probabilities; two track plots with
  their bands (one agreed, one disputed period).
- Data: spent seeds 340 and 341 for development; seeds 380 and 381 once registered.
