---
title: "Kickoff: repairing the time-late control's evidence (ctl v2)"
date: 2026-11-30T18:30
tags: [kickoff, spec-044]
---

The owner now favours the time-late mode. This task is the first of four time-late steps the
owner chose: repair `ctl`, the standing time-late system, then make it robust to bearing errors
the model does not hold, give it an uncertainty that can be shown, and report ambiguity with
ownship advice. Every later step reads `ctl`'s evidence. Spec: `specs/044-ctl-v2/ (developed as 042)`. Nothing is
trained.

<!-- truncate -->

## Where we are

- `ctl` (declared at margin 1, quiet probability 0.01) has been the standing time-late system
  since spec 017. The synthesis of specs 013 to 019 is in
  [the time-late account](./2026-11-15-time-late-synthesis.md).
- Its evidence carries defects that review panels recorded and left alone because the code was
  registered ([spec 015's repair](./2026-11-13-time-late-repair.md) and its review). The
  largest sit at the edges of the prior's support and at the solver's 10 s duration floor,
  exactly where invented manoeuvres sit. There, the evidence over-credits a small manoeuvre by
  1 to 3.5 nats. Smaller ones: no acceleration limit on a combined manoeuvre, an unpaired
  speed term, a leg tail that is zero for periods of 98 minutes or more, one start for the
  no-manoeuvre history, and lost curvature on short interior legs.

## Where this task moves to

- SRD §5 and §9 (owner, 2026-11-30).
- Acceptance: the repaired evidence (prior version 4) agrees with a direct numerical integral
  of the posterior, including at the edges and duration limits where version 3 is shown to
  miss. Each small repair has a test that fails on version 3. `ctl v2` is then compared with
  `ctl` on fresh seeds 376 and 377 under a registration that passes the new linter.
- Plan:
  1. Build a brute-force integrator to test against.
  2. Write prior version 4 behind a switch, one repair at a time.
  3. Run each repair alone and all together on spent seeds, against version 3.
  4. Register, then run validation and test on CI.
- Risks: the repair may cut false manoeuvres on quiet targets and miss real ones on busy
  targets; the integral's tolerance must be fixed before the development run; CPU families move
  the search, so every comparison runs inside one job.
- Stop: if version 4 cannot be made to agree with the integral at the edges, the record says so
  and no registration follows.

## How progress will be shown

- Evidence against the brute-force integral across each support edge and the duration floor,
  for version 3 and version 4 (test histories, no seed).
- Each repair's effect on the held-course false-manoeuvre rate, one-manoeuvre targets called
  quiet, the first candidate's accuracy, and declared-track error (spent seeds 335 to 347).
- `ctl ÷ ctl v2` by split with paired intervals and shares, by thirds of the bound (test seed
  377).
