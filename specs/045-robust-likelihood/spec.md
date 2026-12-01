# Feature Specification: ctl under bearing errors its model does not hold

**Feature Branch**: `045-robust-likelihood` (developed on `claude/project-thread-rc8fca`)

**Created**: 2026-12-01

**Status**: Draft

**Input**: Owner programme, 2026-11-30, step (b): robustness to bearing errors the model does
not hold. Step (a) (spec 044, developed as 042) closed at development on 2026-12-01 with `ctl` unchanged.
Nothing is trained; CPU only.

**SRD traceability**:
- §5 (references on the same rows, paired statistics clustered by period, fresh seeds,
  registration before results) and §9, 2026-11-30 (the owner's programme).
- `ctl` as the standing time-late system: owner 2026-11-14 (spec 017).
- What is open: spec 016's panel ("Not delivered: a Huber cost, a whitened fit"; the control
  "knows the generator's error family" and "does nothing under bias"; one-manoeuvre targets
  called quiet 0.29 with correlated errors); spec 015's gaps where the simulator's assumptions
  fail (search ÷ oracle 1.4 correlated, 1.5 outliers) "have no classical remedy yet".

## Background

`ctl` handles mismatched bearing errors before its search, not inside it. Wild bearings are
edited out by a median rule. Correlated error is handled by one wider standard deviation for
every bearing, set from the correlation estimated from the bearings' second differences: right
for range, course and speed, but blind to the error's short-time structure, so it is cautious
about when a manoeuvre happened (spec 016, research R3). A slowly varying bias has no remedy.
The evidence the search ranks histories by is computed under independent Gaussian errors.

Spec 044 taught that a change to the evidence moves the declaration: the declaration settings
were tuned on top of the old likelihood. Every comparison here therefore reports each variant
at its own tuned declaration and at `ctl`'s.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A likelihood that holds correlated error (Priority: P1)

A researcher can run `ctl` with a whitened likelihood: the bearing errors treated as a
first-order correlated process whose correlation is estimated from the bearings themselves, in
the fit and in the evidence.

**Why this priority**: correlated error costs the most where `ctl` is weakest: missed
manoeuvres (0.29 to 0.40 of one-manoeuvre targets called quiet).

**Independent Test**: on simulated periods with correlated error, the whitened fit's residuals
are white (lag-one autocorrelation near zero); with independent error the whitened likelihood
equals `ctl`'s to numerical precision.

**Acceptance Scenarios**:

1. **Given** independent errors, **When** the correlation estimate is below `ctl`'s threshold,
   **Then** the variant is `ctl` exactly.
2. **Given** a correlated split, **When** histories are scored, **Then** the evidence is computed
   from the whitened residuals and their determinant, not from a widened sd.

---

### User Story 2 - A likelihood that tolerates outlying bearings (Priority: P1)

A researcher can run `ctl` with a Huber cost on the bearings, in the fit and consistently in the
evidence, with and without the wild-bearing editing in front of it.

**Independent Test**: on clean data the Huber variant is within numerical precision of `ctl` on
most periods; the evidence of a history is a proper normalised density (its integral over a
bearing's error is 1); with 5% outliers no fitted bearing residual dominates the cost.

---

### User Story 3 - A slowly varying bias (Priority: P2)

A researcher can run `ctl` with a bias term: a slow additive bearing bias (a low-order shape
over the period) fitted with each history, with its prior in the evidence.

**Why this priority**: bias is the one condition where nothing `ctl` does helps (spec 016:
1.00); it may be unidentifiable from the target's motion, which this story measures.

**Independent Test**: on data without bias the fitted bias is near zero and the evidence prefers
the no-bias model by about its Occam factor; on biased data the fitted bias tracks the true one
where the geometry separates them.

---

### User Story 4 - What each part buys, on spent seeds (Priority: P1)

A researcher sees, on spent periods not yet looked at, each part alone and all together against
`ctl`, each at `ctl`'s declaration and at its own declaration tuned on a separate set of spent
periods.

**Independent Test**: a development record with one row per variant and split, on the same
periods in one job, with the decided quantities below.

---

### User Story 5 - Registered comparison on fresh seeds (Priority: P1)

The owner sees whether `ctl-robust` (the variant chosen by a rule written before the
development run is read) should replace `ctl`, decided on a fresh test seed under a
registration that passes the registration linter.

**Acceptance Scenarios**:

1. **Given** the registered rule, **When** the test seed is scored, **Then** the record states
   the rule's output (replace, keep, or not separated) and nothing stronger.

### Edge Cases

- Correlation estimated where there is none (independent errors): the variant must reduce to
  `ctl`.
- Outliers inside a true manoeuvre: Huber must not explain the manoeuvre away as outliers.
- Bias that mimics a manoeuvre or a range change: report where bias and motion are not
  separable instead of claiming a gain.
- Held-course periods: the false-manoeuvre rate under each variant, with its own declaration.
- CPU-family differences in the search (spec 024): every comparison inside one job.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every registered code path, plan and record (including `ctl`) MUST stay as it is;
  each part is a new switch.
- **FR-002**: The whitened likelihood MUST use a first-order correlated error model whose
  parameters are estimated from the period's own bearings (no truth), in the fit and the
  evidence; below `ctl`'s correlation threshold it MUST equal `ctl`.
- **FR-003**: The Huber likelihood MUST be a normalised density on each bearing's error, used in
  the fit and in the evidence, with its threshold fixed before the development run is read.
- **FR-004**: The bias term MUST be fitted with each history with a stated prior on its size,
  its parameters counted in the evidence.
- **FR-005**: Each part MUST have unit tests: reduction to `ctl` where it should; the density
  integrates to one; the evidence of a fit with the part matches a brute-force integral within
  a stated tolerance on small cases.
- **FR-006**: The declaration (margin, quiet probability) MUST be tuned per variant on spent
  periods separate from the development periods, by a rule written before either is read: the
  setting with the lowest median range error on the manoeuvring splits whose held-course false
  rate is not above `ctl`'s at its own setting.
- **FR-007**: On spent seeds, each part alone and all together MUST be reported against `ctl` on
  the same periods in one job, at `ctl`'s and at its own declaration: range, course and speed
  ratios with median per-period ratio, shares better, twice as good and twice as bad, period
  count, a both-end trim and thirds of the bound; held-course false-manoeuvre rate; one-manoeuvre
  targets called quiet; first candidate right; time per period.
- **FR-008**: The registered comparison MUST use fresh seeds 378 (validation) and 379 (test),
  claimed in the seed registry before anything is generated, on the splits correlated, outliers
  2% and 5%, bias, Annex B and held course, under a registration that passes the linter.
- **FR-009**: The registered harm clause MUST bound a cost with an interval wholly below a
  stated line (spec 041's lesson), on Annex B and held course, in range, course and speed, and
  in the held-course false-manoeuvre rate.
- **FR-010**: Every record MUST store, per period, the declared history's spans, kinds and
  fitted sizes, the variant's estimated error parameters, and each path member's evidence parts,
  so that a later diagnosis needs no re-run (spec 044's lesson).
- **FR-011**: The outcome MUST be stated as the registered rule's output.
- **FR-012**: Nothing is trained; no paid compute is used.

### Key Entities

- **Likelihood variant**: one of white (`ctl`'s), whitened, Huber, bias, or a combination;
  selected per prior by a switch.
- **ctl-robust**: `ctl` with the variant and declaration the registered rule chose.
- **Declaration setting**: margin and quiet probability, tuned per variant.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Each part reduces to `ctl` where its model says nothing is wrong, shown by tests.
- **SC-002**: The development record gives each part's effect on every decided quantity, at two
  declarations, from one job.
- **SC-003**: The test record states, from a registration with no linter errors, whether
  `ctl-robust` replaces `ctl`, with intervals, period counts and shares on every split.
- **SC-004**: Where a part helps, the record says on which kind of period (by thirds of the
  bound, and whether `ctl` had the history right), and where it costs.
- **SC-005**: A review panel can recompute every headline figure from the committed records.

## Assumptions

- The mismatch conditions are spec 010's (`configs/gateh/conditions.json`): `corr-central`,
  `out-central`, `out-harsh`, `bias-central`; the generator family is the one `ctl` was built
  on, so this measures robustness inside the simulator, not to real sensors.
- Development on spent seed 341 (spec 016's test seed) at ordinals not read by spec 044 (48
  onward), with declaration tuning on a second spent seed (340, spec 016's validation seed).
- Runs go through `timelate.yml` on CI with a new runner key (owner approval for this
  programme's run branches, 2026-11-30).
- Out of scope: the "some manoeuvre" question (spec (d)); prior version 4 (spec 044 closed it);
  an unknown overall σ (spec 010 found it did nothing); a learned component.
