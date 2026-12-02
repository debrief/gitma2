# Feature Specification: the time-late programme as a whole (steps a to d)

**Feature Branch**: `claude/project-thread-rc8fca`
**Created**: 2026-12-02
**Status**: Done
**Input**: Owner 2026-12-02, "Close (d), write up the programme" (decision card after spec 047's
development reading). A synthesis: no gate, no registered result, nothing trained, no new seed.

## What it delivers

- `scripts/research/tl_programme_synthesis.py`: every figure of record from specs 044 to 047
  (`experiments/20261130-tl11-dev/`, `20261201-tl12r-dev/`, `20261201-tlp-dev/`,
  `20261201-tlu/`, `20261202-amb-dev/`) into `experiments/20261202-tl-programme/tables.md` and
  `summary.json` (with the inputs' digests). Nothing typed by hand.
- `scripts/research/tl_programme_charts.py`: two figures from that summary.
- Write-up `site/blog/2026-12-02-time-late-programme.md` and slides
  `site/blog/2026-12-02-time-late-programme-slides.md`; kickoff
  `site/blog/2026-12-02-time-late-programme-kickoff.md`.
- Two reviewers (fidelity, critical); their findings and my answers in
  `experiments/20261202-tl-programme/review.md`.

## Acceptance

- Every figure in the write-up is in `tables.md` or names its record.
- Each figure carries its standing (test or development) and its comparator.
- A standing system's known faults are listed beside what was tried against it.
- Withdrawn and never-tested items are listed.
