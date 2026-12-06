---
title: "The time-late control on real ship tracks: simulation flatters it"
date: 2026-12-05T12:00
tags: [write-up, spec-049]
---

Every time-late result before this one was measured on targets that move as Annex B says. Spec
049 put real ship tracks under the project's simulated ownship and bearings. The tracks are
public-domain AIS reports from NOAA for 2025, and each real track was paired with an Annex B
twin. The standing system `ctl` is about twice as bad on the real tracks as on their twins, while
every other system we score does better on them. By the rule registered beforehand, Annex B
simulation does not stand in for real targets when judging `ctl`. `ctl` still leads C″ on real
tracks, by a small average margin, and a prior fitted to real tracks helps only a minority of
periods.

<!-- truncate -->

## What was done

- **Data.** The raw AIS subset is committed under `real/ais/`: 52 days, 4,160 vessels and 2.75
  million reports, fetched on CI. Days and vessels are split into development, validation and
  test by hash.
- **Tracks.** Each 2-hour underway period was cleaned, smoothed with a Whittaker smoother and
  resampled to 5-second rows. Manoeuvres were derived from the smoothed course and speed.
- **Engagements.** Each real track got a simulated ownship and 1° bearings. Its twin is an Annex B
  target started from the same state, with the same ownship stream and noise draws. Because the
  ownship steers on its own target, the two geometries diverge after the start.
- **Systems scored on every period.** `ctl` (declared at margin 1, quiet probability 0.01), C″, a
  search under the period's own prior (on real tracks, a prior fitted to the development tracks),
  the reference told the period's manoeuvre table, one leg, the IMM and the EKF.

The study was registered before validation, in `experiments/20261204-real-decision/`. Validation
used seed 382, 97 periods on 11 days, and passed the soundness check: the twins' told-history
reference read an efficiency of 1.08. The test used seed 383, 395 periods on 29 days, and was
scored once (`experiments/20261205-real-test/`).

Two changes were recorded before any validation result was read. One validation track, a fishing
vessel with 17 derived manoeuvres, did not finish within a CI job's six hours. Periods with more
derived manoeuvres than the search may declare (10) are now left out, which removed 5 of the 400
test periods. The test also ran in shards of five.

## Results

| reading | test | median | by the rule |
|---|---|---|---|
| R1 `ctl` real ÷ twin | 2.14 [1.81, 2.51] | 2.13 | Simulation does not stand in |
| R2 C″ ÷ `ctl`, real | 1.17 [1.05, 1.31] | 1.05 | `ctl` stays standing |
| R3 `ctl` ÷ fitted-prior search | 1.16 [1.08, 1.25] | 1.00 | Adopt the fitted prior |

Intervals are bootstrapped over source days.

## What the panel narrowed

Three reviewers approved with findings and reproduced every figure (`review.md`). Their
corrections are the substance of this write-up.

- **R1 measures `ctl`'s mismatch, not how hard real targets are.**
  - The twin is matched in its start and draws, not in difficulty. It carries about four
    manoeuvres to the real track's one.
  - The real period's range bound is about half the twin's. C″, one leg, the EKF and the IMM are
    all better on the real tracks.
  - `ctl`'s excess sits where it declares manoeuvres. On real periods with no derived manoeuvre
    R1 is 1.32; with one or more it is 4.31. On a quiet real track where `ctl` declares nothing, it
    beats its twin.
  - So Annex B overstates `ctl`'s accuracy and its lead over the filters. EKF ÷ `ctl` is 24 on the
    twins and 2.1 on the real tracks.
- **The derived table is blind to slow and small turns.**
  - Synthetic turns run through the same pipeline were never found at 0.05–0.12 °/s. Turns of
    20–25° at 0.3 °/s were never found either.
  - Real periods with no derived manoeuvre still drift a median 19° in course over two hours.
    That curvature is invisible to the table but not to the bearings: a constant-velocity fit to
    the noise-free bearings leaves a median χ² of 756.
  - So `ctl`'s "false" manoeuvres on quiet real tracks (2.4 a period) are not false. The bound on
    real periods is optimistic, the reference told the derived history means nothing there, and
    the development finding that real targets manoeuvre "a quarter as often" partly measures the
    detector.
  - The leading candidate for R1 is slow, persistent course curvature that Annex B lacks. It is
    a candidate, not a tested cause.
- **R2 is a small average shift.**
  - The median is 1.05, and `ctl` is better in 55% of periods. The shift sits mostly in the
    tight-bound third, and the course median is 1.02.
  - It clears the line by 0.05. On the twins `ctl`'s lead over C″ is about 5.
- **R3 changes the typical period by nothing.**
  - The median is 1.00. The gain is where the fitted prior declares fewer manoeuvres than `ctl`
    (1.34 on those periods; 1.01 where both declare the same number).
  - It is a manoeuvre-rate correction fitted to a censored table in Annex B's form, not real
    manoeuvre statistics.
  - The comparison is also not prior-only: `ctl` pools two priors, while the challenger runs one
    search under one prior. "Adopt" can mean only provisionally. `ctl` with the fitted prior in
    its pool has not been scored.

## What this can and cannot say

**It can say:**
- On 2025 US coastal AIS tracks of vessels underway and well covered, under a simulated ownship
  and 1° bearings, `ctl` is about twice as bad as on Annex B targets and still slightly ahead
  of C″.
- Results measured only on Annex B simulation overstate `ctl`.

**It cannot say:**
- Anything about the sensor: bearings are simulated, Gaussian and independent.
- Anything about association, which is certain here, or about ownship tactics, since the
  ownship steers on the true target.
- Anything about other regions, other years, or vessels below 3 knots.
- Anything about R1 by vessel class or range band, which were not read.

## What follows (owner's choice)

My recommendation is to model slow course wander before fitting any further prior. That means
adding it to the simulator and giving `ctl` a motion it can fit. Two smaller items are a derived
table that sees slow turns, and a scored `ctl` with the fitted prior in its pool. The
[slides](/blog/2026/12/05/real-tracks-slides) carry the figures.
