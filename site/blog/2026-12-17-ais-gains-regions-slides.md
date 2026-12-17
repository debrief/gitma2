---
title: "Slides: real ship motion and track regions, recommendations"
date: 2026-12-17T12:00
tags: [slides]
---

import Slides from "@site/src/components/Slides";

The owner asked for five ways to do better on AIS-like (real ship motion) targets in the
time-late mode, and for ways to show the track as regions, with range as a line of changing
probability rather than a symmetric bar. This deck gives a ranked recommendation for both. It
runs nothing and spends nothing: every figure is quoted from an existing record, named on its
slide.

<!-- truncate -->

<Slides slug="2026-12-17-ais-gains-regions" />

## In short

- **Real ship motion.** Every gain on real targets so far (`ais-smooth` 1.31, the AIS-trained
  model 1.5) has cost on Annex B targets. Ranked: (1) tell the system the target type and pick
  the motion prior from it; (2) stop `ctl`'s correlated-error check reading motion misfit as
  sensor correlation; (3) infer the type with a chooser, after an oracle ceiling; (4) keep `ctl`'s
  manoeuvres and smooth only between them; (5) learn each vessel's motion over several periods.
- **Regions.** First check, free, whether the AIS model's existing log-normal range head is
  calibrated on real targets. Then a range profile for `ctl` over its top histories with
  conformal scaling per third of the bound; a learned histogram head (cap $5) only if a learned
  output would be carried; ensembles as a "motion model doubtful" flag, not as the region;
  particles as a slow reference only.
- Every method inherits its motion model, and on real targets that model is the main error.

## Sources

`experiments/20261210-ais054-test/` (seed 401), `20261210-ais054-retest/` (seed 405),
`20261209-ctlx-dev/`, `20261209-aissmooth-dev/`, spec 018 `20261115-tl6/`, spec 037
`20261126-rmis/`, spec 046 `20261201-tlu/`, spec 039 `20261129-pic/`.

## Not achieved

- Steps A and B are not run. Step C (owner 2026-12-17) is: the AIS model's range spread is calibrated on spent seed 401, also conditionally (`experiments/20261217-ais054-calib/`).
- The diagrams and the analyst display are schematics and a mock-up, not data.
