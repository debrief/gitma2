---
title: "Kickoff: the time-late control on real target tracks"
date: 2026-12-03
tags: [kickoff, spec-049]
---

Every time-late result so far was measured on targets that move as Annex B says. This task puts
real ship tracks (public-domain AIS reports from NOAA) under the project's simulated ownship and
bearings, and asks how much worse the standing control `ctl` is on real kinematics than on
Annex B targets at matched geometry, and how much of that the manoeuvre prior explains.

<!-- truncate -->

## Where we are

- The time-late programme (specs 044 to 048) closed with `ctl` standing; research note 16 ranked
  changing the information first in potential size, and real kinematics as the one mismatch test
  the simulator cannot supply.
- Under simulated wrong priors the gaps were 1.15 to 2.1 and nothing classical closed them
  (specs 017 to 019). Every mismatch tested so far came from the same generator family.

## Where this task moves to

- SRD §1 and the constitution are amended (owner merges): public-domain AIS target kinematics
  come into scope, committed raw. Spec: `specs/049-real-tracks/`.
- Plan: fetch and commit the selected raw reports on CI; build 2-hour real periods at 5 s with a
  manoeuvre table derived from the track; simulate an ownship, bearings and an Annex B twin for
  each; develop on one split, register, then score validation and test once.
- Estimands: R1 `ctl` real ÷ twin; R2 C″ ÷ `ctl` on real tracks; R3 `ctl` ÷ a search under a
  prior re-fitted to real tracks; R4 false and missed manoeuvres.
- Risks: NOAA positions are one a minute (short turns smeared; measured first, a raw-rate source
  otherwise); merchant traffic is mostly straight; real tracks have no true manoeuvre times, so
  the reference is told a derived segmentation.

## How progress will be shown

- Track plots of real periods beside their twins, with `ctl`'s declared manoeuvres.
- R1 to R3 by thirds of the bound and by vessel class; Annex B's densities against real leg
  lengths, turn sizes and speed changes.
