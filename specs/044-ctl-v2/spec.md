# Feature Specification: ctl v2, the standing time-late control with its recorded defects repaired

**Feature Branch**: `044-ctl-v2` (developed and recorded as 042; renumbered because another session's 042 merged first) (developed on `claude/project-thread-rc8fca`)

**Created**: 2026-11-30

**Status**: Closed at development (owner, 2026-12-01): `ctl` stands unchanged; see
`experiments/20261130-tl11-dev/`. User Story 4 (the registered comparison) was not run.

**Input**: Owner decision, 2026-11-30: the time-late mode is the one the owner favours; of a
ranked time-late programme the owner chose, in order, (a) repair `ctl`, (b) robustness to
bearing errors the model does not hold, (c) an uncertainty that can be shown, (d) an
ambiguity report and ownship advice. This spec is (a). Nothing is trained; CPU only.

**SRD traceability**:
- §5 (references on the same rows, paired statistics clustered by period, fresh seeds,
  registration before results) and §9, 2026-11-30 (the owner's decision).
- `ctl` as the standing time-late system: owner 2026-11-14 (spec 017), restated by spec 019's
  synthesis and, for long engagements, as the base of `ctl-prior` (owner 2026-11-21).
- Defects recorded and not repaired, because the code was registered:
  `experiments/20261113-tl3/review.md` (spec 015's panel: findings 4 and 5 and "Prior, small and
  recorded, not repaired"), `experiments/20261115-tl6/review.md` (spec 018's panel, "Recorded,
  not repaired").

**Owner decisions this spec implements**:
- 2026-11-30: repair `ctl` first, then (b), (c), (d).
- Standing: `ctl` (declared at margin 1, quiet probability 0.01) is the standing time-late
  system; 10% is the materiality threshold for headroom.

## Background

`ctl` searches over manoeuvre histories and ranks them by a Laplace evidence under Annex B's
prior and a broadened one. Spec 015 repaired the evidence's duration volume (prior version 3),
and its panel then found that the repair "is not finished":

- **Edges of the prior's support.** Version 3 gives every factor without a Gaussian residual
  a volume equal to the reciprocal of its density. Where the fitted parameter sits on the
  Gaussian shoulder of a soft-uniform factor, the shoulder's residual adds curvature that the
  stand-in does not know about: density × volume for a turn is 0.80 just inside the support and
  0.08 just outside (2.3 nats; 3.0 at the rate's edge). Invented manoeuvres sit there: 179 of
  212 declared held-course periods had a manoeuvre parameter at or outside a support edge.
- **The solver's duration box.** A manoeuvre's duration is bounded to 10–900 s by the solver.
  The prior mass of a duration inside the box is 0.37 for a 5° turn and 0.03 for 1.7°, where
  Laplace assumes 1: 1.0 to 3.5 nats of over-credit.
- **Smaller ones.** A combined manoeuvre (turn and speed change) has no acceleration
  constraint (invented ones reach 0.21 m/s² at the 90th percentile; the generator's maximum is
  far lower); the speed after a change is unpaired (0.1 to 0.3 nats); `_leg_tail` returns 0
  for periods of 5,868 s or more, so the no-manoeuvre history's leg term is −690.8 instead of
  about −40; the no-manoeuvre history is scored from one start (flipped 2 of 212
  declarations); interior legs under the 300 s minimum lose their curvature.

Spec 015's panel also found that a history-by-history evidence compares one mode with "no
manoeuvre", and that, integrated over where a manoeuvre might be, Annex B's prior favours
"some manoeuvre" on a quiet target. That is a property of the question, not a defect, and is
out of scope here (it bears on spec (d)).

Every later step of the owner's programme reads `ctl`'s evidence. Repairing it first stops
the defects being built into new results.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - An evidence that is right at the edges (Priority: P1)

A researcher can check that the evidence of a history equals a direct numerical integral of
its posterior, not only at interior points but where the fitted parameters sit at or beyond
the edges of the prior's support and at the solver's duration limits.

**Why this priority**: the defects above sit exactly where invented manoeuvres sit.

**Independent Test**: on small histories (none, one and two manoeuvres of each kind) with
parameters placed inside, at and outside each support edge and at both duration limits, the
repaired evidence is within a stated tolerance of a brute-force integral; version 3 is shown
to miss by the amounts the panel recorded.

**Acceptance Scenarios**:

1. **Given** an invented 2° turn whose fitted duration is at the 10 s floor, **When** its
   evidence is computed, **Then** it credits only the prior mass inside the solver's box.
2. **Given** a turn just outside the angle support, **When** its evidence is computed, **Then**
   density × volume changes smoothly across the edge (no jump of 2 nats).

---

### User Story 2 - Small prior errors repaired (Priority: P1)

A researcher sees each small recorded error fixed and tested: a combined manoeuvre's duration
follows the generator (the longer of the turn's and the speed change's), the speed after a
change is paired with its change, the leg tail is right for long periods, the no-manoeuvre
history is scored from its best start, and interior legs under the minimum keep their
curvature.

**Independent Test**: one unit test per repair, each failing on version 3 and passing on
version 4.

---

### User Story 3 - What the repair changes, by repair (Priority: P1)

A researcher sees, on spent periods, what each repair alone and all together change in the
quantities later work reads: the held-course false-manoeuvre rate, the share of
one-manoeuvre targets called quiet, the first candidate's accuracy, and the declared track's
error against `ctl`.

**Why this priority**: spec 015's panel asked for this and did not get it.

**Independent Test**: a development record on spent seeds with one row per repair and one for
all, on the same periods, in one job.

---

### User Story 4 - ctl v2 against ctl on fresh seeds (Priority: P1)

The owner sees whether `ctl v2` (`ctl` with prior version 4 under Annex B and the broadened
prior; nothing else changed) should replace `ctl` as the standing system: decided on a fresh
test seed under a registration that passes the registration linter.

**Independent Test**: a test record with `ctl ÷ ctl v2` in range, course and speed by split,
paired per period with an interval clustered by period, the held-course false-manoeuvre rate,
and the one-manoeuvre-called-quiet share.

**Acceptance Scenarios**:

1. **Given** the registered rule, **When** the test seed is scored, **Then** the record states
   the rule's output as the outcome (replace, keep, or not separated) and nothing stronger.

### Edge Cases

- A history whose fit sits at a corner of the box (two factors at limits at once).
- A period of 2 hours or more (the leg tail's former failure).
- A combined manoeuvre whose speed change is longer than its turn.
- A history with no manoeuvres whose best start differs from C″'s.
- A repair that changes almost nothing on held course but moves busier targets.
- CPU-family differences in the search (spec 024): every comparison inside one job.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every registered code path, plan and record (including `ctl` and prior versions
  1 to 3) MUST stay as it is; the repair is a new prior version selected by a switch.
- **FR-002**: Prior version 4 MUST give each factor without a Gaussian residual (a change's
  size, a change's duration given its size, the first leg's start) a contribution equal to its
  prior mass integrated against the posterior's conditional along that parameter, restricted
  to the solver's bounds, so that the result is continuous across support edges and correct at
  the duration limits.
- **FR-003**: A combined manoeuvre's duration density MUST be that of the longer of a turn's
  and a speed change's durations, as the generator draws it, which constrains its acceleration.
- **FR-004**: The speed after each change MUST be part of that change's factor, so its
  constraint is paired with its volume.
- **FR-005**: The leg's tail MUST be computed in closed form and be right for any period length.
- **FR-006**: The no-manoeuvre history MUST be fitted from the best of the same nominal starts
  the search uses.
- **FR-007**: Interior legs under the minimum MUST keep the curvature of their density.
- **FR-008**: A brute-force integrator of the posterior over a history's open parameters MUST
  exist for tests, and version 4 MUST agree with it within a tolerance fixed before the
  development run, at interior points, at and beyond each support edge and at both duration
  limits.
- **FR-009**: On spent seeds, each repair alone and all together MUST be reported against
  version 3 on the same periods in one job: held-course false-manoeuvre rate, one-manoeuvre
  targets called quiet, first candidate right, declared track error (range, course, speed).
- **FR-010**: `ctl v2` MUST be compared with `ctl` on a fresh validation seed (376) and a
  fresh test seed (377) on the splits `ctl` was decided on (Annex B, busier targets, wild
  bearings, correlated errors, held course), under a registration that passes `tma2-reglint`.
- **FR-011**: Every ratio MUST be reported with its median per-period ratio, the shares better,
  twice as good and twice as bad, the period count, a both-end trim, and by thirds of the bound.
- **FR-012**: The outcome MUST be stated as the registered rule's output.
- **FR-013**: Nothing is trained; no paid compute is used.

### Key Entities

- **Prior version 4**: the prior and its evidence pairing with the repairs above; selected by
  `version: 4`, for both the Annex B and the broadened prior.
- **ctl v2**: `ctl` with prior version 4; every other setting unchanged.
- **Brute-force integral**: the posterior integrated over a history's open parameters on a
  grid, with the remaining parameters by Laplace; a test oracle, not a system.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the test histories, version 4's evidence is within the registered tolerance
  of the brute-force integral everywhere, including at and beyond every support edge and at both
  duration limits; version 3's errors there are shown and match the panel's figures.
- **SC-002**: Each small repair has a test that fails on version 3 and passes on version 4.
- **SC-003**: The development record gives each repair's effect separately on four quantities.
- **SC-004**: The test record states, from a registration with no linter errors, whether `ctl v2`
  replaces `ctl`, with intervals, period counts and shares on every split.
- **SC-005**: A review panel can recompute every headline figure from the committed records.

## Assumptions

- The defects are as the panels recorded them; each is confirmed in the code before it is
  repaired, and anything found not to be a defect is recorded as such.
- Seeds: development on spent seeds 335 to 347 (time-late periods of generator 0.6.0); 376
  validation and 377 test, claimed in `configs/seeds.json` before anything is generated.
- Runs go through `timelate.yml` on CI with a new runner key; the search's cost per period is
  about that of `run4`.
- The repair may make the evidence favour fewer manoeuvres where it over-credited invented
  ones; whether that costs missed manoeuvres on busier targets is what the test decides.
- Out of scope: the "some manoeuvre" question spec 015's panel raised, robustness to
  mismatched bearing errors (spec (b)), uncertainty (spec (c)), and `ctl-prior`'s hand-over
  defect (a long-engagement item; recorded for spec (b) or later).
