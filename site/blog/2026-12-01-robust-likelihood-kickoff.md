---
title: "Kickoff: the time-late control under bearing errors its model does not hold"
date: 2026-12-01T12:00
tags: [kickoff, spec-045]
---

This is step (b) of the owner's time-late programme: make `ctl`, the standing time-late system,
robust to bearing errors its likelihood does not hold (correlated errors, outlying bearings, a
slow bias). Step (a) closed at development with `ctl` unchanged. Spec:
`specs/045-robust-likelihood/`. Nothing is trained; CPU only.

<!-- truncate -->

## Where we are

- [Step (a), ctl v2](./2026-12-01-ctl-v2-slides.md), closed at development: repairing the
  evidence raised false manoeuvres on quiet targets, because the declaration had been tuned on
  top of the old evidence's errors. `ctl` stands unchanged.
- `ctl` handles mismatch before its search, not inside it: wild bearings are edited out and a
  correlation widens one sd for every bearing. The evidence is still computed under independent
  Gaussian errors. Open since [study L](./2026-11-14-time-late-learned.md): with correlated
  errors 0.29 of one-manoeuvre targets are called quiet; under bias nothing `ctl` does helps.

## Where this task moves to

- SRD §5 and §9 (owner, 2026-11-30).
- Three likelihood switches, each reducing to `ctl` where its model says nothing is wrong:
  a whitened (first-order correlated) likelihood, a Huber cost that stays a normalised density,
  and a slow bias fitted with each history with its prior in the evidence.
- Plan:
  1. Build each switch with tests (reduction to `ctl`, density integrates to one, evidence
     against a brute-force integral).
  2. Tune each variant's declaration on spent seed 340 by a rule fixed beforehand.
  3. Development run on spent seed 341 (periods not read before): each part alone and together,
     at `ctl`'s declaration and at its own.
  4. Register `ctl-robust`, then validation seed 378 and test seed 379 on CI.
- Risks: the bias may not be separable from the target's motion; a Huber cost may explain a
  real manoeuvre away; a new likelihood shifts the declaration again (spec 042's lesson).
- Stop: if no part helps on development at its own declaration without raising held-course
  false manoeuvres, the record says so and no registration follows.

## How progress will be shown

- `ctl ÷ variant` per split and quantity, at both declarations, with medians and shares
  (development, seed 341).
- Held-course false manoeuvres and one-manoeuvre targets called quiet per variant.
- Whitened residual autocorrelation and fitted bias against the truth on example periods.
- The registered comparison by thirds of the bound (test seed 379).
