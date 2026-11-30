---
title: "Kickoff: a gate that follows the errors it can see"
date: 2026-11-29T23:00
tags: [kickoff, spec-042]
---

The hardened cut control still declares a manoeuvre on one quiet target in three under bearing
errors. This task builds the two things its review said were not tried: a gate whose threshold
follows the row's own estimate of the errors, and a declaration that always compares with "no
manoeuvre". Spec: `specs/042-following-gate/`, the owner's choice after spec 041. Nothing is
trained.

<!-- truncate -->

## Where we are

- [Spec 041](/blog/2026/11/29/harden-cut-control): a stricter declaration took the cut
  control's false manoeuvres on quiet targets from 62% to 32% of engagements under the primary
  error condition, and to 3% or under elsewhere, for about 5% in range on manoeuvring targets.
  Preferred to the unhardened control; not a real-time candidate.
- Its post-hoc grid: a gate on a split scan at one fixed threshold leaves 3% false under the
  primary condition for a 3% cost there, and costs 13% on clean data, where the threshold is ten
  times what the scan's null needs ([spec 040](/blog/2026/11/29/steady-leg-headroom): 95th
  percentile 10 with white errors, 113 under the primary mix).
- Two thirds of the hardened control's remaining false moments carry two or more manoeuvres:
  the declaration compares each history with the next and can stop before "no manoeuvre".
- Standing: C″ for real-time estimates, C frozen. The cut controls are controls, not carried.

## Where this task moves to

- SRD §5 and §7, Annexes A and B. A registered study with a rule written first; not a gate.
- Plan:
  1. A gate with two threshold levels, the higher one where the row's own estimates say the
     errors are not white: wild bearings were edited out, or the estimated correlated share is
     high. It reads only what the cut control already computes.
  2. A last look: the declared history must beat the history with no manoeuvre by a margin.
  3. Choose settings on spent seeds 321 and 375, with single-error-kind runs added so that no
     cost hides in a condition nobody scored.
  4. Fix the rule and forecasts; score fresh seed 376 once under six conditions, quiet and
     manoeuvring targets, every control read from the same searches; three reviewers.
- The rule: gain if the false rate on quiet targets under the primary condition is wholly below
  the hardened control's; and the cost in range on manoeuvring targets must lie wholly below 5%
  on clean and primary data. Spec 041's rule only asked that a cost above 5% not be proven.
- Risks, known before the first run:
  - The flags see outliers and minute-scale correlation. They do not see a slow bias, and the
    primary condition has one. If the gate works there, it may be because the primary condition
    also has outliers. Two conditions are scored to find out: slow bias alone, and the primary
    mix without its outliers.
  - A raised threshold costs accuracy wherever the flag fires on a manoeuvring target, so the
    cost is scored under each error kind alone.
- Stop rule: if on the spent seeds no setting brings the primary-condition false rate under
  half the hardened control's with a pooled range cost under 3% on every manoeuvring condition
  measured, say so and register that as the result.

## How progress will be shown

- False manoeuvres on quiet targets by control and condition, six conditions, as a bar chart
  (seed 376, about 300 engagements a condition).
- The cost on manoeuvring targets by condition, with intervals and the 5% line.
- How often each flag fires by condition: what the gate can and cannot see.
- Each part alone: the gate, the last look, each flag.
- No track plots: the study scores declarations and pooled errors.

## 2026-11-30: how it went

The stop rule fired in two development steps and no fresh seed was used. The risk list above
missed one component of the primary condition, the untold bearing sd, and that turned out to be
the main one. The account is in the [write-up](/blog/2026/11/30/following-gate).
