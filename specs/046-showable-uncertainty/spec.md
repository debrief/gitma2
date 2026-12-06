# Feature Specification: an uncertainty the time-late control can show

**Feature Branch**: `claude/project-thread-rc8fca`
**Created**: 2026-12-01
**Status**: Specified
**Input**: Owner's time-late programme, step (c) "a showable uncertainty" (2026-11-30; steps (a) and (b) closed at development 2026-12-01 with `ctl` unchanged). SRD §1 (an estimate with its uncertainty), constitution (calibration is measured per slice).

## Background

`ctl` (spec 016's combined control, declared at margin 1, quiet probability 0.01) is the
standing time-late system. It states a track and a history of manoeuvres, but nothing about how
far to trust either. What exists and what failed:

- **Candidate probabilities.** Evidence-normalised probabilities over the best few histories
  (temperature 3) were calibrated on Annex B data in Gate T (first right 0.61 against stated
  0.54) and badly overconfident under busier targets (0.22 against 0.52); spec 015 found the
  first candidate right 0.64.
- **A range spread.** Spec 018's mixture of candidates' Laplace range sds needed a scale factor
  that did not transfer between seeds (1.95 tuning, 2.68 test; coverage 0.897 [0.870, 0.923]):
  honest where candidates disagree, too narrow where the mixture is confident.
- **Gates 3 and 4** (real-time E): a single temperature beat a learned head; coverage averaged
  over rows hid failure on unsettled rows; a course interval above about 90° is vacuous.
- **Spec 030 and 032**: inflated covariances reached coverage by being too wide (median d² far
  from its nominal value).

The operator needs two statements per period: how likely the declared history is (and its
alternatives), and an interval for range, course and speed at every moment that holds at its
stated level in each kind of situation, including the ones the simulator's model does not hold.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Intervals for range, course and speed (Priority: P1)

For every row of a period `ctl` states a 90% interval for range (as a ratio), course and speed.
The interval combines the spread within each candidate history (its Laplace curvature) and
between candidates (where they disagree), with two scale factors per quantity fitted on spent
seeds, and a course interval is replaced by "undetermined" where it would exceed 90° half-width.

**Acceptance**: on a fresh seed the stated 90% interval covers the truth on 0.85 to 0.95 of
rows in every registered slice (by thirds of the bound, by candidates agreeing or disputed, by
split), with period-bootstrap intervals; its median normalised squared error is reported beside
coverage; it beats a constant-width interval in interval score.

### User Story 2 - History probabilities (Priority: P1)

`ctl` states the probability that its declared history is right (and of up to two alternatives),
from the evidence with one temperature fitted on spent seeds, and "unsure" where the
probability is under one half.

**Acceptance**: on a fresh seed, stated against observed rates agree within interval in bins
and by a calibration slope; read by number of manoeuvres and by split.

### User Story 3 - What fails under mismatch is said, not hidden (Priority: P2)

Under the error and prior mismatches of spec 016 (correlated, outliers, bias, busier targets)
the intervals and probabilities are scored separately; where they fail the record says by how
much and a simple flag that uses no truth (candidates disputed, evidence per bearing far from its
expected value) is checked as a warning.

**Acceptance**: coverage and reliability per mismatch split in the record; the flag's ability
to pick out failing periods reported (share flagged, coverage flagged and not).

### Edge Cases

- A candidate with a singular curvature: its within-spread is undefined; the row takes the
  between-candidate spread and is counted in its own slice.
- Course on a period whose bearings do not determine it: "undetermined", never an interval of
  the whole circle; the share of such rows is reported.
- One candidate only: probability 1 is not stated; the probability comes from the elimination
  path (the next history down), so "certain" needs a margin.
- Periods where `ctl` fails to answer: counted as uncovered in an "all periods" reading beside
  the answered-rows reading.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Per row, a 90% interval for range ratio, course and speed from the declared
  history's Laplace sd and the candidates' spread, each scaled by factors fitted on spent seeds.
- **FR-002**: Per period, probabilities of the declared history and up to two alternatives, from
  the evidence along the elimination path and the pooled candidates at one fitted temperature.
- **FR-003**: Course is "undetermined" where its 90% half-width would exceed 90°.
- **FR-004**: The fit uses spent seeds only, and is one fit for all splits (no per-split
  factors, which would use the condition's label).
- **FR-005**: A registered comparison on fresh seeds (validation 380, test 381), registration
  file and lint before any result; criteria stated so the burden of proof is on the claim
  ("wholly within" a band, not "not wholly outside").
- **FR-006**: Every reading by slice: thirds of the bound, candidates agreeing or disputed,
  settled or unsettled rows, split; each with a period-bootstrap interval and the row and period
  counts.
- **FR-007**: The median normalised squared error (and the share of rows over the 99th
  percentile of its nominal distribution) beside every coverage.
- **FR-008**: A constant-width control (one width per quantity fitted on the same data) and the
  uninflated Laplace interval scored beside.
- **FR-009**: `ctl`'s track and declared history are unchanged by this work (asserted).
- **FR-010**: Nothing trained; CPU only.

### Key Entities

- **Stated interval**: per row and quantity, a 90% interval or "undetermined".
- **History probability**: per period, the declared history's probability and alternatives.
- **Calibration fit**: the scale factors and temperature, their seed and the digest of the data.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Coverage of the 90% range interval within [0.85, 0.95] on the pooled test rows and
  on each registered slice of Annex B data (interval wholly inside the band for the pooled
  figure; overlapping it for slices, with the slice sizes stated).
- **SC-002**: Interval score better than the constant-width control on Annex B data (interval
  wholly below 1 for the ratio).
- **SC-003**: Stated history probabilities agree with observed rates: calibration slope interval
  contains 1 and the pooled difference interval lies within ±0.05.
- **SC-004**: Mismatch splits reported with the same readings; no criterion passes or fails on
  them (they show where the statement must not be trusted).
- **SC-005**: `ctl`'s track and history identical to the standing system on every period.

## Assumptions

- `ctl` stays as it is; the uncertainty is a read-out of its candidates and curvature.
- 90% is the stated level (95% intervals for course are vacuous too often); the owner may ask for
  another.
- Development on spent seeds 340 and 341 (ordinals beyond those specs 044, 045 and the proposer
  check used); fresh seeds 380 validation and 381 test.
- Range carries the main claim; course and speed are scored and reported with the same rules.
