---
title: "Kickoff: what a better steady-leg detector has to deliver"
date: 2026-11-29T14:00
tags: [kickoff, spec-040]
---

A stand-alone investigation of the steady-leg problem produced five hypotheses about why our
real-time system falls short of a solve told the true manoeuvre times. They came from a cruder
simulator and a cruder solve than ours. This task measures them here, with oracles only, before
any new detector is built. Spec: `specs/040-steady-leg-headroom/`, from the owner's work order.

<!-- truncate -->

## Where we are

- [Spec 039](/blog/2026/11/29/prior-informed-control): a classical system that searches over
  manoeuvre histories is 1.2 to 1.4 times better than C″-robust in range, by repairing C″'s
  failures. Whether the learned regressor's edge is prior knowledge is still open. Three
  reviewers approved with findings.
- The gap that matters: C″-robust is 1.65 times the solve told the true manoeuvre times on clean
  bearings and 1.89 times under the primary mismatch.
- Research notes 14 and 15 hold the brief and the stand-alone findings. One question is already
  answered from the code: the told-truth solve does not bound speed or range, and it fits a
  chord across each change.
- Standing: C″ for real-time estimates, C frozen.

## Where this task moves to

- SRD §5 and §7, Annexes A and B. Measurement experiments with decision rules written first; not
  a gate. No detector is built.
- Plan:
  1. **E1**: for every true change, the cost of leaving it out of the solve, against whether C″
     found it. Are C″'s misses detectable at all?
  2. **E2**: the null distribution of a split statistic on held-course targets, by bearing-error
     condition and window length. What threshold means a false-alarm rate?
  3. **E3**: the true structure, altered: transitions shifted, lengths fixed, undetectable
     changes left out, hard limits on speed and range added. What does the solve need?
  4. Develop on spent seed 321; quote one run on fresh seed 374; three reviewers.
- Decision rules, read on intervals:
  - over two thirds of C″'s misses undetectable closes "fewer misses" as having no headroom;
  - a shift of a minute costing over 1.3 makes timing the main requirement;
  - bounds worth under 0.85 go into every system;
  - a detectable-only reference within 1.1 replaces told-truth as the ceiling.
- Risks: the stand-alone solve's sensitivities may not carry over to a chord fit; omission cost
  is not additive; held-course targets need their own ranges file.
- Stop rule: none; every outcome, including "undecided", is a result.

## How progress will be shown

- Omission cost against C″'s outcome, as a cross-tabulation and a chart by kind of change.
- The threshold table by condition and window.
- Each oracle variant against the told-truth solve, with intervals and by how tight the bound is.
- One page: which of the five hypotheses held.
