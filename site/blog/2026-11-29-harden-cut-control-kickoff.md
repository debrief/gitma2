---
title: "Kickoff: fewer false manoeuvres from the cut control"
date: 2026-11-29T17:00
tags: [kickoff, spec-041]
---

The cut control is the best real-time segmenter we have measured, and it declares manoeuvres
that did not happen. This task asks whether classical means can remove most of those without
giving back its accuracy, and what an estimate can be made to cost. Spec:
`specs/041-harden-cut-control/`, the owner's choice after spec 040. Nothing is trained.

<!-- truncate -->

## Where we are

- [Spec 040](/blog/2026/11/29/steady-leg-headroom): under bearing errors C″'s main fault is
  false transitions, not misses. The cut control of
  [spec 039](/blog/2026/11/29/prior-informed-control) is at 1.17 times the solve told the true
  manoeuvre times on clean bearings and 1.33 under the primary error condition, where C″ with
  the robust solve is at 1.71 and 1.98.
- Its faults: on targets that hold their course it declares a manoeuvre on 15% of engagements
  with clean bearings and 62% under the primary condition. It takes about 13 seconds an estimate.
- A split test's null is known by condition and window length (spec 040, E2): editing wild
  bearings and a short window bring it most of the way back.
- Standing: C″ for real-time estimates, C frozen. The cut control is a control, not carried.

## Where this task moves to

- SRD §5 and §7, Annexes A and B. A registered study with a trade rule written first; not a gate.
- Plan:
  1. Make each hardening measure switchable: a declaration margin and quiet probability,
     wild-bearing editing, an effective bearing sd, a threshold from the scan's null, a
     short-window check of a declared manoeuvre.
  2. On spent seeds 321 and 374, measure each measure alone and together, on held-course and on
     manoeuvring engagements. Choose settings by a rule written before the runs are read.
  3. Measure cheaper variants: a start from the previous scored moment's history; fewer
     candidates.
  4. Fix estimands, the trade rule and forecasts; score fresh seed 375 once; three reviewers.
- The trade rule: the hardened control is preferred only if its false-declaration rate on held
  course under the primary condition is wholly below the unhardened one's, and its range error
  on manoeuvring targets is not wholly worse by more than 5% on clean or primary data.
- Risks: every measure that stops false declarations also stops true ones, so the trade may
  have no good point; a warm start can lock in a wrong history; the control was built on this
  simulator's error family.
- Stop rule: if on development data no setting halves the primary-condition false-declaration
  rate within the 5% accuracy line, say so and register that as the result.

## How progress will be shown

- False declarations on held course by system and condition, as a bar chart (seed 375,
  held-course ranges, about 300 engagements a condition).
- The trade: false-declaration rate against range error on manoeuvring engagements, one point
  per setting on development data, the registered setting marked.
- Each system against the told-truth solve in range, course and speed, clean and primary (500
  manoeuvring engagements of seed 375).
- Seconds per estimate against accuracy for the cheaper variants.

**Added 29 November 2026: process checks.** Two checks now run in CI. The first is a seed
registry (`configs/seeds.json`, `tma2-seeds`). It records who claimed each seed from 314 onward
and refuses a second claim, after seeds 349–351 and 362–363 were each claimed twice by parallel
sessions. The second is a registration linter (`tma2-reglint`). It checks a study's
`registration.json` for the faults its review panels kept finding: tail statistics without
shares, cost clauses that put the burden of proof on harm, rules that cannot fire, and lines
inside the planned interval's noise. See
[Registering a study](/process/registration).
