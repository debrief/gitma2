---
title: "Kickoff: an ambiguity report and ownship advice for the time-late control"
date: 2026-12-02
tags: [kickoff, spec-047]
---

Step (d) of the owner's time-late programme. `ctl` declares one history of manoeuvres and says
nothing about the others the bearings cannot rule out. This task gives it two read-outs: a report
of the alternatives it cannot exclude and what difference they make to the track, and advice on
which ownship leg over the next minutes would best tell them apart. Both are scored in simulation
against simple rules, on spent seeds first.

<!-- truncate -->

## Where we are

- Steps (a) and (b) closed at development ([ctl v2](./2026-12-01-ctl-v2-slides.md),
  [bearing-error likelihoods](./2026-12-01-robust-likelihood-slides.md)); step (c) was registered
  and scored ([showable uncertainty](./2026-12-01-showable-uncertainty-slides.md)): by the rule
  course intervals and the history probability passed, but the panel found the probability fails
  the spec's own criterion and is flat across manoeuvre counts, and nothing is shown yet. `ctl`
  stands unchanged.
- Known: about 0.44 of wrong declared histories are ambiguous at an evidence threshold of 3; the
  number of ownship turns in a period decides range; research note 16's ghost family exists but
  explains little on seed 341.

## Where this task moves to

- SRD §1 (an estimate with its uncertainty); `specs/047-ambiguity-advice/`.
- Acceptance: an "ambiguous" flag that uses no truth and picks out periods whose declared history
  is wrong better than the evidence gap alone, spec 046's probability or the count of ownship
  turns; advice that beats a lead-lag rule at the same number of ownship turns, and beats holding
  course, in `ctl`'s range error after the decision.
- Plan: (1) the report from `ctl`'s stored candidates, with the running Box–Hill discrimination
  between their predicted bearings; (2) a continuation simulator that replaces the ownship's leg
  after a decision time, with common bearing noise across policies; (3) the advice over a fixed
  menu of legs; (4) development on spent seeds 340 and 341; (5) the owner decides whether to
  register on seeds from 382.
- Risks: candidates may differ mostly in small manoeuvres that no ownship leg separates within
  20 minutes, so the advice may reduce to "turn"; the stop is a development reading where the
  advice is not ahead of lead-lag or hold by more than its interval.

## How progress will be shown

- The flag's rates, flagged and not, against its controls; an example period with its alternatives
  drawn as tracks; the advice's error ratios against each policy by thirds of the bound and by
  number of true manoeuvres; one engagement continued under each policy.
- Data: spent seeds 340 and 341, ordinals beyond those of specs 044 to 046.
