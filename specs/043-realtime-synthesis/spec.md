# Spec 043: the real-time segmenter track as a whole (synthesis of specs 039–042)

**Created**: 2026-11-30

**Status**: a synthesis. No gate, no registered result, nothing trained, no new seed.

**Input**: owner, 2026-11-30, after spec 042 (PR 67): option B, "stop the real-time segmenter
track here and write specs 039 to 042 up as a whole". This follows the pattern of spec 019 (the
time-late track) and spec 034 (the long-engagement track).

**SRD traceability**: §1 (scope), §5 (references on the same rows), §7 (the plan's controls),
Annexes A and B (steady-leg segmentation).

## What this spec does

- **One account of the real-time segmenter track:** specs 039 (a classical control given the
  generator's priors: the cut control), 040 (where the gap between C″ and the solve told the true
  manoeuvre times lies), 041 (the cut control hardened on targets that hold their course) and 042
  (a gate that follows the estimated errors; stopped at development twice).
  - **What stands:** C″ for real-time estimates; C frozen; the hardened cut control (`cut-hard`)
    as the preferred cut control, a control and not a candidate.
  - **What each study decided, and under which convention:** registered test figures (seeds 373,
    374, 375), post-hoc figures on spent seeds, and development figures (spec 042) kept apart.
  - **What was withdrawn or narrowed by the panels and reviewers.**
  - **What was never tested.**
  - **What would justify reopening the track.**
- **Figures of record:** `scripts/research/rt_synthesis.py` reads them from the committed records
  of specs 039 to 042 and writes `experiments/20261130-rt-synthesis/tables.md` and
  `summary.json`. Nothing is typed by hand.
- **Out of scope:** the regressor studies (specs 037, 038) are cited where the cut control is
  compared with the fine-tuned regressors; the time-late and long-engagement tracks are closed and
  are not re-read.
- **Review:** reviewers read the account against the records before it is published. Their
  findings go in `experiments/20261130-rt-synthesis/review.md`.

## Requirements

- **FR-001:** every number comes from a committed record, with its system, its comparator, its
  seed and its standing (registered test, post hoc on a spent seed, or development).
- **FR-002:** each figure is quoted in the wording of the panel or reviewer that decided it.
- **FR-003:** the standing systems are stated with their known faults beside their gains.
- **FR-004:** spread is reported beside geometric means wherever the record holds it.
- **FR-005:** what was withdrawn is listed with what replaced it, including the explanations of
  mine that reviewers found untested.
- **FR-006:** what was never tested is listed, and so are the conditions for reopening.

## Success criteria

- **SC-001:** the reviewers find every quoted figure in the records and no claim beyond them.
- **SC-002:** a write-up, a slides post and a deck are published. AGENTS.md records the track as
  closed unless the owner reopens it.
