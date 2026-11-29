# Feature Specification: steady-leg headroom, where the gap to the told-truth solve lies

**Feature Branch**: `040-steady-leg-headroom` (developed on `claude/lucid-wright-y1xstj`)

**Created**: 2026-11-29

**Status**: Draft

**Input**: the owner's work order of 28 November 2026 ([owner-draft.md](owner-draft.md), written
as "Spec 037 (proposed)"), and the owner's choice of option A the same day: run it as spec 040
after spec 039, with six amendments, E4 as a spec of its own, and fresh seed 374.

**SRD traceability**:
- §5 (references on the same rows, efficiency per slice, paired clustered statistics, fresh
  seeds), §7 (the plan's controls), Annex A and Annex B (steady-leg segmentation). No gate row:
  measurement experiments with comparisons and decision rules fixed beforehand.
- Research notes 14 (the brief) and 15 (the stand-alone theory note), whose five hypotheses this
  spec re-measures against generator 0.6.0, segmenter C″ and the physics layer. Spec 017
  (`timelate/detect.py`: omission cost on time-late periods), spec 038 and spec 039 and their
  panels' reviews.

**Owner decisions this spec implements**:
- 2026-11-28: the work order; option A. Decision thresholds as written (two thirds and one
  third; 1.3; 0.85; 1.1), read as "interval wholly beyond the line".

**Standing of the systems**: nothing is built to be carried and no detector is built. C is
frozen. Every structure given to the solve here is an oracle, labelled so.

**Why this**: a stand-alone investigation produced five hypotheses about why C″ falls short of
the solve told the true manoeuvre times. They came from a cruder simulator and a cruder solve,
and they decide what a better detector must deliver, so they have to be measured here first.

## Amendments to the work order (agreed 2026-11-28, and from spec 039's panel)

1. Decision rules read on intervals: a rule fires only when the interval lies wholly beyond its
   line; otherwise the outcome is "undecided" and is reported as that.
2. E1 also computes each change's omission cost using only the bearings up to each scored row,
   because C″ is causal and scored there.
3. E2 draws held-course engagements from `configs/regress/held-course-ranges.json`: MAN2 has
   none at the scored rows.
4. E3 states what happens when an altered transition crosses a scored row, another change or
   the minimum leg.
5. E4 (the joined-leg splitter at scale) is its own spec, after this one.
6. Thresholds under mismatch are stated in the robust solve's own cost units, with the
   conversion recorded (E0).
7. From spec 039's panel: the cut control (`cut-ctl`) and C with edited bearings (`c2-edit`) are
   scored beside C″ in E1 and E3; hard limits on speed and initial range go inside the told-truth
   solve by constraint, not through `headroom/profile.py`; E2 includes the cut control's
   false-declaration rate on held course; wherever "the same prior for every system" is required
   the broadened manoeuvre prior is named.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Are C″'s misses detectable? (E1, H1; Priority: P1)

A reader sees, for every true target change, how much the solve's cost rises when that change is
left out, and whether C″ found it. The share of C″'s misses that lie under a detection threshold
decides whether "fewer misses" has any headroom.

**Independent Test**: a cross-tabulation of omission cost (noise-free and realised; all data, to
the next change, and to each scored row) against C″'s outcome (found within two minutes, found
late, missed), by kind, range and whether ownship zigs in the following leg; the same for the
cut control and C with edited bearings.

**Acceptance Scenarios**:

1. **Given** the fresh seed, **When** E1 is run once, **Then** the record states the share of
   C″'s misses under 25 in the plain solve's cost units on clean data, and under E2's threshold
   under the primary condition, with intervals.
2. **Given** that share, **Then** the rule returns one of: no headroom (interval wholly above
   two thirds), H1 rejected (wholly below one third), or undecided.

---

### User Story 2 - What threshold means a false-alarm rate? (E2, H2; Priority: P1)

A reader sees the null distribution of a linearised split statistic on held-course engagements,
by bearing-error condition and by window length, and so what threshold would hold a stated
false-split rate.

**Independent Test**: a table of the scan maximum's 95th and 99th percentiles and the
false-split rate at 25, for each condition, for windows of the whole history, 40, 20 and 12
minutes, with and without wild-bearing editing, and with bearings dropped during and for two
minutes after ownship's turns.

**Acceptance Scenarios**:

1. **Given** the ported scan, linearised at the fitted solution, **When** run on held-course
   engagements, **Then** the threshold table is published beside the stand-alone figures.
2. **Given** E1's detectability, **Then** the rule states whether any window of 12 minutes or
   more gives under 10% false splits under the primary condition at a threshold that keeps half
   of the changes detectable.

---

### User Story 3 - What does the solve need from a segmentation? (E3, H3 to H5; Priority: P1)

A reader sees how the estimate changes when the true structure is altered: transitions shifted,
their length fixed, their midpoints jittered, undetectable changes left out, and hard limits on
speed and initial range added.

**Independent Test**: the paired ratio of each oracle variant to the told-truth solve as it
stands, in range, course and speed, clean and under the primary condition, by thirds of the
bound, beside one leg, C″, C with edited bearings and the cut control.

**Acceptance Scenarios**:

1. **Given** the variants' rules fixed beforehand, **When** scored once on the fresh seed,
   **Then** each of the three decision rules returns fired or undecided with its interval.
2. **Given** a variant that cannot be formed for an engagement (an altered transition would
   cross a scored row or another change), **Then** that engagement is handled by the stated rule
   and counted.

### Edge Cases

- A change that begins before a scored row and ends after it: the told-truth solve gives it a
  knot only where the knot is at or before the row; variants keep that convention.
- A shifted transition that would overlap its neighbour or leave a leg under five minutes: the
  shift is clipped to the largest value that keeps both, and the clipped share is reported.
- The robust solve's cost is not in σ² units: thresholds for the primary condition are stated in
  its whitened χ² and the conversion recorded.
- An omission refit that lands in another minimum (cost lower with the change removed): counted
  and reported; the cost is floored at zero.
- Single-omission cost is not additive: T-det (leaving all undetectable changes out at once) is
  the joint check, and is read as such.

## Requirements *(mandatory)*

### Functional Requirements

**E0**

- **FR-001**: The two facts about the existing solve are recorded from the code
  ([e0.md](e0.md)): it does not bound speed or range; it fits a chord between knots at a
  change's start and end, with the bearings inside at full weight. The cost-unit conversion for
  the robust solve is measured and added.

**E1: omission cost**

- **FR-010**: For every true change that has begun by the data cut-off: the rise in the solve's
  cost when that change's knots are removed, other changes held. Computed on noise-free and on
  realised bearings; with all data, with data up to the next change, and up to each scored row.
- **FR-011**: Cross-tabulated against each system's outcome for that change (C″, C with edited
  bearings, the cut control): found within two minutes, found later, missed; with the delay.
- **FR-012**: Stratified by kind, range, and whether ownship zigs during the following leg.
- **FR-013**: The decision rule of the work order, on intervals (amendment 1).

**E2: the null of the split statistic**

- **FR-020**: The linearised scan (brief 5.6) is ported to `src/tma2/detect/`, linearised at the
  fitted solution, with unit tests including truth isolation: called with the truth removed, the
  output is identical.
- **FR-021**: The scan maximum is recorded on held-course engagements under each bearing-error
  condition and the primary condition, for the four window lengths, with and without editing,
  and with ownship-turn dropouts.
- **FR-022**: The cut control's false-declaration rate on the same held-course engagements is
  recorded beside (amendment 7).
- **FR-023**: The threshold table and the decision rule of the work order, on intervals.

**E3: oracle variants**

- **FR-030**: Variants T0, T-shift (−120, −60, +60, +120, +240 s), T-len (1, 2 and 4 minutes
  about the true midpoint), T-jitter (sd 30 s and 60 s, seeded), T-det, T-bounds and
  T-det-bounds are formed from the true structure by rules fixed before the quoted run, and
  scored through the standing harness at the standard scored rows.
- **FR-031**: T-bounds constrains target speed and initial range to the ranges file's limits
  inside the solve. `physics/layer.py` is not edited; the constraint is added by a subclass.
- **FR-032**: The three decision rules of the work order, on intervals, with the statistic
  named: the paired per-engagement ratio's geometric mean, with the median and the shares twice
  as good and twice as bad beside it. For T-shift at ±60 s the rule fires if either sign's
  interval lies wholly above 1.3.
- **FR-033**: Every ratio is also given by thirds of the range bound.

**Rules of evidence**

- **FR-040**: Development on spent seed 321. Each of E1 to E3 is then run once on fresh seed 374
  and only that run is quoted. Seed and commit are in each experiment's README. At least 500
  engagements for E1 and E3; E2's size is set by the held-course yield and stated.
- **FR-041**: Same rows for every system; clean and the primary mismatch both; paired
  per-engagement ratios with a bootstrap interval over engagements.
- **FR-042**: Anything that plays the part of an algorithm receives only time, bearings,
  validity, the stated sd and ownship's track, and has a truth-isolation test. Oracles are
  labelled "oracle" in every table.
- **FR-043**: Any use of the simulator's ranges is listed in the README, and every system in a
  comparison is given the same; the cut control's broadened prior is named.
- **FR-044**: The stand-alone scripts are not imported.

**Deliverables**

- **FR-050**: `experiments/<date>-headroom-e1/`, `-e2/`, `-e3/`, each with a README: question,
  comparison written beforehand, result, decision, seed and commit.
- **FR-051**: Brief section 11 updated: each stand-alone row marked confirmed, revised or
  rejected. A one-page summary for the owner: which of H1 to H5 held, and the recommended next
  spec. Three reviewers; a kickoff post now, a write-up and a slides post before the PR.

### Key Entities

- **Omission cost**: the rise in the solve's cost when one true change is removed, others held.
- **Scan maximum**: the largest linearised split statistic over candidate times in a window.
- **Oracle variant**: the true structure with one stated alteration.
- **Detectable change**: one whose omission cost is over the threshold.

## Success Criteria *(mandatory)*

- **SC-001**: Each of H1 to H5 is marked confirmed, revised or rejected on repository data, with
  the figure, its interval and the stand-alone figure beside it.
- **SC-002**: Each decision rule returns fired or undecided, and the record says which.
- **SC-003**: A threshold table by condition and window is published.
- **SC-004**: The quoted runs use one fresh seed, once; no detector is built; C is unchanged.
- **SC-005**: The owner can read from one page what a better detector has to deliver first.

## Assumptions

- Seeds: 321 development, 374 the quoted run; the next fresh seed is 375.
- The told-truth solve is the robust solve on the true segmentation (`robust-true`), as specs
  037 to 039 used it.
- Omission cost is computed in the plain solve on clean data and in the robust solve under
  mismatch.
- CPU only, on CI.

## Out of Scope

- Any new detector, learned or classical; any change to C; real data.
- E4, the joined-leg splitter at scale: its own spec.
- Causal re-placement of knots, a structure prior, "unknown" labelling.
- The three separating controls spec 039's panel proposed for the cut control (the owner's
  choice; not part of the work order).
