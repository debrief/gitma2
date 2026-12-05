# Feature Specification: slow course wander, in the simulator and in `ctl`

**Feature Branch**: `claude/project-thread-gr2gjz`
**Created**: 2026-12-05
**Status**: Specified
**Input**: Owner 2026-12-05, "Model slow course wander", chosen from spec 049's follow-ons (the
others: score `ctl` with the fitted prior in its pool; stop). Numbered 052 because 050 and 051
belong to open PR 73. A registered study, not a gate; nothing trained; CPU only.

## Background

Spec 049 scored the standing time-late system `ctl` on real AIS target tracks under a simulated
ownship and bearings. Its panel narrowed what that record supports
(`experiments/20261205-real-test/review.md`):

- `ctl` is about twice as bad on real tracks as on their Annex B twins (R1 2.14 [1.81, 2.51]).
  Every other system does *better* on the real tracks, and the real bound is half the twins'.
  The excess sits where `ctl` declares manoeuvres: 1.32 on periods with no derived manoeuvre,
  4.31 with one or more, and `ctl` declares on 82% of "quiet" real periods.
- Real targets wander. On real periods with no derived manoeuvre the course moves a median 19°
  in two hours (90th percentile 57°). A constant-velocity fit to their noise-free bearings
  leaves a median χ² of 756 against 0.9 for a smoothed straight line.
- The derived manoeuvre table cannot see slow or small turns. It found none of 15 synthetic
  turns at 0.05–0.12 °/s, so the "false" manoeuvres are not false.
- Annex B has no target wander. Generator 0.6.0's wander is the *ownship's*: an AR(1) course
  error of 1.5° with a 60 s time constant, which reverts to the mean and does not drift.
- `ctl`'s motion model is straight legs joined by constant-rate arcs. It can only represent a
  slow drift as a chain of declared manoeuvres.

The leading explanation of R1 is that real targets drift slowly and persistently, and that
`ctl` has nothing to fit that drift with except manoeuvres. The record could not separate that
from slow turns or from error in the derived table. This spec tests the explanation on both
sides:

- **In the simulator:** a twin with wander fitted to real tracks. Does `ctl` find it as hard as
  the real track?
- **In `ctl`:** a motion model that lets the target wander, fitted to real tracks (amended after
  US1: wander integrated out of the bearing likelihood, not curved legs).
  Does it beat `ctl` on real tracks without losing on Annex B targets?

## User Scenarios & Testing *(mandatory)*

### User Story 1 - What real wander looks like (Priority: P1)

Characterise the course and speed of real development tracks *between* derived manoeuvres:

- course-rate and speed-rate statistics;
- their persistence (autocorrelation, or the spectrum at periods from minutes to hours);
- course range over 30, 60 and 120 minutes;
- all of the above by vessel class.

Fit candidate processes and compare them by held-out likelihood on development tracks:

- an integrated Ornstein–Uhlenbeck course rate;
- a random walk in course;
- piecewise-constant course rate (curved legs).

Development tracks only; nothing here uses a seed.

**Acceptance**: a development record gives the table, the candidates' fitted parameters and
held-out likelihoods, and the chosen process with a one-line reason. ~~The chosen process,
simulated, reproduces the real course-range distribution: median and 90th percentile at 120
minutes within 20% of the real values.~~ *Amended 2026-12-05 after US1
(`experiments/20261205-wander-dev/`), before any registered result:* no parametric process met
that line, and real tracks fail it against real tracks: the two vessel halves differ by 39% at
the 90th percentile. The wander twin therefore resamples real development wander (US2), and
the record reports the fresh tracks' course ranges beside the wander twins' and beside the
half-to-half spread.

### User Story 2 - A wander twin (Priority: P1)

Beside each real period and its Annex B twin, a **wander twin**: the same Annex B target, start,
ownship stream and noise draws, with wander added to its course and speed. *Amended after US1:*
the wander is a development quiet period's own course deviation c(t) − c(0) and speed ratio
v(t) / v(0), and the period is drawn by the twin's own stream. Speed wander is material: the
median speed range over 2 hours is 1.0 knot. Wander draws come from a stream of their own, so
the Annex B twin is unchanged byte for byte. Wander at zero must reproduce the Annex B twin
exactly.

**Acceptance**:

- The Annex B twin is unchanged.
- The wander twin's quiet stretches match the real course-range distribution within US1's
  tolerance.
- The derived-table pipeline, run on wander twins, declares manoeuvres at a rate comparable to
  real quiet periods. This is reported, not a gate.

### User Story 3 - A motion `ctl` can fit (Priority: P1)

`ctl-w`: `ctl` with a bearing likelihood that knows targets wander. *Amended after US1:* wander
is better described as a mean-reverting course whose intensity varies from stretch to stretch
(sd 12.5°, time constant 110 minutes) than as curved legs. Curved legs score 2,000 held-out
nats worse. So `ctl-w` does not add a rate per leg. It keeps `ctl`'s unknowns, history search,
priors and declaration. Its bearings' covariance gains the lateral (and, from speed wander,
along-track) displacement that such a process produces, seen at the line of sight, scaled by an
intensity k chosen on development data. The evidence then integrates wander out instead of
explaining it with manoeuvres.

**Acceptance**:

- With k = 0, `ctl-w` equals `ctl` on a fixed set of periods (same histories, tracks within
  1 mm on one machine).
- A unit test checks the whitened likelihood against a dense covariance solve, and checks that
  the covariance's log-determinant does not depend on the history, so it cancels between
  histories.
- On development data, `ctl-w` declares fewer manoeuvres on quiet real periods than `ctl`. This
  is reported, not a gate.

### User Story 4 - The registered comparison (Priority: P1)

`ctl`, `ctl-w`, C″ (read as a track) and the IMM and EKF as tracks are scored on fresh real
tracks, on their Annex B twins and on their wander twins.

Estimands are paired per period and bootstrapped over source days, with range first and course
and speed beside. Each is read by thirds of the bound and by periods with no derived manoeuvre
against one or more.

- **W1, the gain on real tracks**: `ctl` ÷ `ctl-w` on real periods. Gain if the interval lies
  wholly above 1.
- **W2, harm on Annex B targets**: `ctl` ÷ `ctl-w` on Annex B twins. Harm if the interval lies
  wholly below 1 in range, course or speed.
- **W3, does the wander twin stand in**: `ctl-w` real ÷ wander twin. It stands in if the
  interval lies inside [1/1.5, 1.5], the line spec 049 used for R1.
- **W4, how much wander explains**: `ctl` real ÷ wander twin against spec 049's R1 on the same
  periods (real ÷ Annex B twin). Reported, no line.
- **W5, declarations**: manoeuvres declared per period on real periods with no derived
  manoeuvre, `ctl` against `ctl-w`. Reported, no line.

**Acceptance**: the registration fixes, before any validation result exists:

- the estimands;
- the wander covariance's parameters, the intensity k and their digest;
- the splits and seeds;
- a soundness check;
- a decision rule:
  - W1 gain and no W2 harm: `ctl-w` replaces `ctl` as the standing time-late system;
  - W1 gain with W2 harm: report a trade, `ctl` stays;
  - otherwise `ctl` stays.
  - Separately, W3 says whether later simulation studies should score on wander twins.

### Edge Cases

- **A derived manoeuvre that is really a fast wander, or wander that is really a slow turn.**
  US1 measures wander only between derived manoeuvres, so its statistics are censored by the
  derived table's blind spots. The record states this, and US2's acceptance checks the fitted
  process against *all* quiet real periods.
- **Speed wander.** Real speed drifts too. It is included only if US1 shows it is material:
  a speed range over 120 minutes whose median exceeds 1 knot.
- **Wander that mimics range information.** Lateral target wander and range can look alike in
  bearings. Report `ctl-w`'s efficiency by thirds of the bound, and its error on Annex B
  held-course twins, which do not wander.
- **Run time.** `ctl` already needed shards of five real periods. A whitened likelihood may
  double it. The plan measures the cost on development data and sizes the shards.

## Requirements *(mandatory)*

- **FR-001**: Development work uses only spec 049's development tracks and its spent seeds
  (348, 382, 383). Registration claims fresh seeds in `configs/seeds.json`, skipping any that
  open PRs claim.
- **FR-002**: The registered test reads **fresh real tracks**: days of NOAA's 2025 data not yet
  fetched, assigned to a new test pool by a fixed rule written before they are fetched. A vessel
  is eligible only if its MMSI hash falls in spec 049's test bucket, so no development vessel
  appears. Raw reports are committed as in spec 049, and no vessel is named in any result.
- **FR-003**: `ctl` runs unchanged (registered code and settings). `ctl-w` is a separate system
  with its own code digest. `ctl`'s registered files are not edited: `ctl-w` wraps or subclasses
  them, as spec 030's carried prior did.
- **FR-004**: The wander source, the wander covariance and k are fitted on development tracks
  only. Their parameters and digest are bound in the decision record.
- **FR-005**: Wander in the twin is drawn from its own stream. With wander off, the twin is the
  spec 049 twin byte for byte (tested).
- **FR-006**: Every paired ratio is reported with its period count, the median per-period ratio,
  the shares twice as good and twice as bad, and a both-ends trim (lessons of specs 016 to 019).
  The pooled reading is split by derived manoeuvre count and by thirds of the bound.
- **FR-007**: The registration passes `tma2-reglint`, and the decision record names every scored
  system before any validation result exists.
- **FR-008**: Before registering, check on development data that each decision clause can fire,
  and run the power calculation for W1 at the planned sample size (spec 042's lesson).
- **FR-009**: Two blog posts (kickoff, slides) and a critical write-up, and a panel reviews the
  test record.

## Success Criteria *(mandatory)*

- **SC-001** *(amended after US1)*: the wander twins' quiet course ranges at 60 and 120 minutes
  are reported beside fresh real tracks' and beside the development half-to-half spread.
- **SC-002**: W1 to W3 reported with intervals on fresh real tracks, scored once, at least 300
  scored periods.
- **SC-003**: The record says, by the registered rule, whether `ctl-w` replaces `ctl`, and
  whether wander twins should replace Annex B twins in later simulation studies.

## Risks

- **Wander is not the cause.** Slow turns or error in the derived table may carry R1. W4 says
  how much wander alone explains. A null on W1 with W4 near R1 points elsewhere.
- **Censored statistics.** Wander fitted between derived manoeuvres understates the drift that
  the table misses. US2 checks against all quiet periods.
- **Identifiability.** Wander and range trade off. `ctl-w` may lose where the bound is tight,
  and W2 and the thirds watch for it.
- **Fresh data.** New days may differ in season and traffic. The new pool's class mix and the
  share of periods kept are reported beside spec 049's.
- **Cost.** CPU only, on CI. If `ctl-w` is more than three times `ctl`'s run time on
  development, the plan reduces the test to what fits and states the power at that size.

## Assumptions

- The owner's choice (2026-12-05) covers the simulator change (a wander twin beside the existing
  twins, not a change to generator 0.6.0 or Annex B) and the new system `ctl-w`. Annex B and the
  SRD are not amended. Making wander part of the standing simulator would be the owner's choice
  after this record.
- Fetching further days of the same CC0 dataset falls within the owner's 2026-12-03 permission.
- C″ and the filters are included as comparators only. No change to them.
