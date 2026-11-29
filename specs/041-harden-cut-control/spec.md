# Feature Specification: harden the cut control on held course

**Feature Branch**: `041-harden-cut-control` (developed on `claude/lucid-wright-y1xstj`)

**Created**: 2026-11-29

**Status**: Draft

**Input**: the owner's choice of option A after spec 040 (2026-11-29): harden the cut control
on held course; classical, CPU only, nothing trained.

**SRD traceability**:
- §5 (references on the same rows, efficiency per slice, paired clustered statistics, fresh
  seeds), §7 (the plan's controls), Annex A and Annex B (steady-leg segmentation). No gate row:
  a registered study with a trade rule fixed beforehand.
- Spec 039 (the cut control and its panel), spec 040 (the scan's null, false declarations on
  held course, the omission cost, and its panel's lessons), spec 016 (the time-late control's
  editing, effective bearing sd and declaration margin).

**Owner decisions this spec implements**:
- 2026-11-29: option A. Nothing is carried by this spec unless the owner says so; C″ stands.

**Standing of the systems**: C is frozen. The cut control as spec 039 scored it is kept as it
is and scored beside, so every change is measured against it.

**Why this**: the cut control is the best real-time segmenter measured (1.17 × the solve told
the true manoeuvre times on clean data and 1.33 under the primary bearing-error condition, where
C″ with the robust solve is at 1.71 and 1.98). Two faults keep it from being a candidate. On
targets that hold their course it declares a manoeuvre that did not happen on 15% of engagements
with clean bearings and 62% under the primary condition. And it takes about 13 seconds an
estimate. This spec asks whether classical means can remove most of the false declarations
without giving back the accuracy, and what the estimate can be made to cost.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fewer false manoeuvres on quiet targets (Priority: P1)

The owner wants to know how often a hardened cut control declares a manoeuvre on a target that
held its course, with clean bearings and under bearing errors, and how that compares with the
control as it stands, with C″ and with C given edited bearings.

**Why this priority**: it is the fault that rules the control out; nothing else matters if it
cannot be reduced.

**Independent Test**: on held-course engagements of a fresh seed, the share of engagements with
at least one declared manoeuvre at a scored moment, for each system and condition, with an
engagement-bootstrap interval.

**Acceptance Scenarios**:

1. **Given** held-course engagements with clean bearings, **When** each system is run at the
   scored moments, **Then** the record states each system's false-declaration rate with its
   interval, and the hardened control's beside the unhardened one's.
2. **Given** the same engagements under the primary condition, correlated errors only and
   outliers only, **When** the systems are run, **Then** the same table is given per condition.
3. **Given** the hardened control's settings, **When** the record is read, **Then** each
   hardening measure's separate effect on development data is stated (one at a time and all
   together), so that no measure is carried on faith.

---

### User Story 2 - Accuracy on manoeuvring targets is kept (Priority: P1)

The owner wants to know what the hardening costs where targets do manoeuvre: range, course and
speed error against the solve told the true manoeuvre times, and the share of detectable changes
missed.

**Why this priority**: a control that never declares has no false declarations; the trade is
the result.

**Independent Test**: on manoeuvring engagements of the fresh seed, hardened ÷ unhardened per
engagement in range, course and speed, clean and primary, with the told-truth solve, C″-robust
and C with edited bearings on the same rows.

**Acceptance Scenarios**:

1. **Given** manoeuvring engagements, **When** every system is scored on the same rows,
   **Then** each system ÷ the told-truth solve is given with its interval, its median
   per-engagement ratio and the shares twice as bad and twice as good, overall and by thirds of
   the range bound.
2. **Given** the true changes and each system's declared manoeuvres, **When** they are matched
   one to one, **Then** the record gives misses of detectable changes, false declarations and a
   chance-overlap rate for the matching.
3. **Given** the registered trade rule, **When** it is applied, **Then** it returns "hardened
   preferred", "unhardened kept" or "undecided", and the record says which.

---

### User Story 3 - A cheaper estimate (Priority: P2)

The owner wants to know what an estimate costs and whether it can cost less without changing
the answer: by starting each scored moment from the previous moment's history, or by searching
fewer candidate histories.

**Why this priority**: 13 seconds an estimate is usable for a study and too slow for a
real-time system; but it only matters if stories 1 and 2 come out well.

**Independent Test**: seconds per estimate on one machine for each variant, with the paired
accuracy ratio of each cheaper variant against the full one.

**Acceptance Scenarios**:

1. **Given** the same engagements on one machine, **When** the full and the cheaper variants
   run, **Then** seconds per estimate and the paired accuracy ratio are stated for each.
2. **Given** a cheaper variant, **When** its declared histories differ from the full one's,
   **Then** the share of estimates that differ is stated, not only the error.

### Edge Cases

- A held-course split still contains a few engagements with a target change: they are left out
  by the truth and counted.
- A scored moment with too few bearings for a short-window check: the check is skipped there and
  counted.
- The hardened control declares nothing on a manoeuvring engagement: its estimate is the
  one-leg fit; scored as such, and counted.
- A cheaper variant warm-started from a wrong history: the comparison is with the full search at
  the same moment, on one machine.
- Bearings lost in ownship's turns are not simulated here (generator 0.6.0); stated as a limit.

## Requirements *(mandatory)*

### Functional Requirements

**The hardened control**

- **FR-001**: The cut control as spec 039 scored it is unchanged and scored beside every
  variant.
- **FR-002**: Hardening uses classical means only, each one switchable: a declaration margin
  and quiet probability; wild-bearing editing; an effective bearing sd estimated from the
  bearings; a declaration threshold informed by spec 040's scan null; a short-window check of a
  declared manoeuvre. Nothing is trained and nothing reads the truth.
- **FR-003**: Settings are chosen on development data (spent seeds) by a rule written before
  the development runs are read: the lowest false-declaration rate under the primary condition
  among settings whose range error on manoeuvring engagements is within 5% of the unhardened
  control's on clean and primary data.
- **FR-004**: Each measure's effect is reported alone and together on development data.

**Scoring**

- **FR-010**: Held-course engagements: the share of engagements, and of scored moments, with at
  least one declared manoeuvre; clean, primary, correlated only, outliers only.
- **FR-011**: Manoeuvring engagements: range, course and speed per engagement against the
  told-truth solve, for the hardened and unhardened controls, C″-robust and C with edited
  bearings on the same rows; means with intervals, medians, shares twice as bad and twice as
  good; overall and by thirds of the range bound.
- **FR-012**: Declared and true manoeuvres are matched one to one; misses are given for all
  changes and for detectable ones (spec 040's omission cost), by time since the change; a
  chance-overlap rate is given from the held-course declarations.
- **FR-013**: Where a figure is said to explain another, a table joins the two.

**Cost**

- **FR-020**: Seconds per estimate for each variant on one machine, with nothing else running.
- **FR-021**: Each cheaper variant's paired accuracy ratio against the full search and the
  share of estimates whose declared history differs.

**Protocol**

- **FR-030**: Development on spent seeds 321 and 374. Estimands, the trade rule and forecasts
  are fixed in a decision record before fresh seed 375 is generated; it is scored once.
- **FR-031**: The trade rule: the hardened control is preferred only if its held-course
  false-declaration rate under the primary condition lies wholly below the unhardened one's
  (paired, engagement bootstrap) and its range error on manoeuvring engagements is not wholly
  worse than the unhardened one's by more than 5% on clean or primary data. Otherwise the
  unhardened control is kept, or the outcome is undecided, and the record says which.
- **FR-032**: Every new code path that computes a derivative or a probability is checked
  against an independent computation in a unit test before any run reads it.
- **FR-033**: Three reviewers given the records, not the conclusions; a write-up and a slides
  post; brief and AGENTS.md updated.

### Key Entities

- **Hardened cut control**: the cut control with a named set of hardening measures and their
  settings; one registered configuration.
- **Declared manoeuvre**: a span the control has declared at a scored moment.
- **False declaration**: a declared manoeuvre on an engagement whose target made no change.
- **Trade rule**: the registered rule that returns preferred, kept or undecided.

## Success Criteria *(mandatory)*

- **SC-001**: The false-declaration rate on held course is stated for the hardened and
  unhardened controls, C″ and C with edited bearings, under four conditions, with intervals.
- **SC-002**: The trade rule returns one of its three outcomes on the fresh seed, and the
  record says which.
- **SC-003**: The cost of an estimate is stated for each variant with its accuracy ratio.
- **SC-004**: Each hardening measure's separate effect is stated.
- **SC-005**: The fresh seed is scored once; C and the unhardened control are unchanged.
- **SC-006**: The owner can read from one page whether the hardened control is a real-time
  candidate and what still rules it out.

## Assumptions

- Held-course engagements come from `configs/regress/held-course-ranges.json`, as in spec 040.
- The primary condition is `all-central`; correlated only and outliers only are `corr-central`
  and `out-central`.
- About 300 held-course and 500 manoeuvring engagements per condition are enough to separate
  rates of 62% and 30%; a rate difference under about 8 points will read undecided.
- The cut control costs about 13 s an estimate, so runs are on CI in shards.
- "Detectable" is spec 040's single-omission cost, with its known limits.

## Out of Scope

- A learned component of any kind; GPU; money.
- Replacing C″ as the standing system: a recommendation at most.
- The joined-leg splitter (E4); bearings lost in ownship's turns; an uncertainty for the
  control's estimate.
- The three separating controls spec 039's panel proposed (history handed to the chord layer,
  C″'s transitions refitted with arcs, a flat-prior cut search), unless one is needed to
  explain a result here.
