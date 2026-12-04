# Feature Specification: the time-late control on real target tracks

**Feature Branch**: `claude/project-thread-gr2gjz`
**Created**: 2026-12-03
**Status**: Specified; waits on the owner's merge of the constitution and SRD amendments (below)
**Input**: Owner 2026-12-03, "Real AIS tracks" chosen from three ideas (an ambiguity bound, real
tracks, a frequency-line sensitivity curve). Research note 16 ("Changing the information", "Real
kinematics": real tracks under simulated bearings are "a model-mismatch test the simulator cannot
supply"). SRD §1 (out of scope: real data) and constitution (mock data only) are amended in the
same PR; this spec does nothing with real data until the owner merges them.

## Background

Every time-late result since spec 013 is measured on targets that move as Annex B says: legs of
10 to 40 minutes (bell shaped), turns and speed changes at Annex B's rates, wander. The standing
system `ctl` carries Annex B's manoeuvre prior inside its evidence, and the true-history
references are told Annex B's structure. What is known:

- Under the simulator's own prior `ctl` is good: about half C″'s error on Annex B targets
  (spec 019's synthesis, 2.1 to 2.4).
- Under a *simulated* wrong prior the gaps are large and unremedied: control ÷ true-prior search
  1.15 to 1.17 (specs 017, 018), control ÷ reference 1.7 to 2.1 by convention; nothing that adapts
  the prior to the period worked (spec 018), and identifying the prior was stopped (spec 019).
- Every mismatch tested so far was drawn from the same generator family (busier targets, a
  shifted leg law). Spec 016's panel: "the mismatch conditions lie inside the model's training
  ranges". No test has used a target that moves as a real vessel does.

Real ships differ from Annex B in ways no split has captured: legs of hours, course changes in
traffic-separation schemes and at waypoints, slow drifts rather than turns, speed changes at
port approaches, fishing patterns. This spec asks one question: **how much worse is `ctl` on
real target kinematics than on Annex B's, at matched geometry, and what part of that is the prior?**
Nothing is trained; CPU only.

## Data (subject to the amendments)

- **Source.** NOAA Office for Coastal Management, *Nationwide Automatic Identification System*
  (MarineCadastre), CC0 1.0 public-domain dedication, U.S. EEZ, positions downsampled to one per
  minute. Credit: U.S. Coast Guard Navigation Center, BOEM, NOAA OCM. Chosen for its licence;
  a raw-rate source (for example the Danish Maritime Authority's) is the alternative if the
  one-minute rate proves too coarse (FR-003).
- **Raw data in the repository** (owner 2026-12-03: "if it's public domain data, I don't mind
  us storing the raw data"). A CI workflow fetches the daily files (the session's container cannot
  reach the host) and commits the **raw reports of the selected vessels and days**, unaltered
  columns, as compressed CSV under `real/ais/` with each source file's name and SHA-256. Whole
  daily files (hundreds of MB) are not committed: GitHub refuses files over 100 MB, and the
  selection rule is recorded so the subset can be checked against the public files. Derived
  periods (local flat-earth frame, time from 0) are built from the committed subset by a
  deterministic builder, so every result traces back to a committed raw report.
- **Units of independence.** Tracks are grouped by source day and region cell; every split is
  a set of whole groups, assigned by a fixed hash before any track is looked at (development,
  validation, test). No vessel appears in two splits (assigned by a hash of its MMSI).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A real-track set that the time-late tools read (Priority: P1)

The builder turns AIS reports into 2-hour target periods in the project's frame: 5-second rows,
position, course and speed, plus a manoeuvre table derived from the track itself (FR-004), in
the same period form `timelate` uses, so `tma2-tlsolve` and `tma2-tlscore` run unchanged.

**Acceptance**: a period's interpolated track passes within a stated tolerance of every AIS
report it spans; reports with implied speed over 40 knots, gaps over 3 minutes, or a speed under
2 knots for more than 10 minutes end or exclude a period; the share of candidate periods kept,
by vessel class and by reason, is in the record; derived periods carry no vessel identifier.

### User Story 2 - Simulated ownship and bearings around a real target (Priority: P1)

For each real target period an ownship is simulated as in Annex B (legs of 20 to 40 min, turns,
held at 3 to 25 km and steered on the true target), and bearings are drawn at 5 s with 1° sd
(and spec 016's mismatch overlays as further splits). Beside each real period, a **twin**:
an Annex B target simulated with the same initial range, speed, ownship track and noise draw,
so that the only difference between a period and its twin is how the target moves.

**Acceptance**: ownship geometry (range, bearing rate, ownship turns in the period) matches
between real periods and twins by construction; the record gives both distributions.

### User Story 3 - The decided comparison (Priority: P1)

On each split, `ctl` (unchanged, standing settings), C″ read as a track, one leg, the IMM and EKF
as tracks, the true-history reference on the derived manoeuvre table, and the search under a
**re-fitted prior** (Annex B's form with its parameters fitted to the development split's real
tracks; development only, never fitted on validation or test) are scored on real periods and on
their twins.

Estimands (paired per period, bootstrapped over source groups, range first, course and speed
beside, by thirds of the bound):

- **R1, the real-kinematics cost**: `ctl`'s error on a real period ÷ on its twin.
- **R2, the standing order**: C″ ÷ `ctl` on real periods (does the standing system still lead?).
- **R3, the prior's share**: `ctl` ÷ re-fitted-prior search on real periods, with the
  true-history reference as a yardstick (not a ceiling).
- **R4, false and missed manoeuvres** against the derived table, and on real periods the
  derived table marks as held course.

**Acceptance**: the registration fixes the estimands, splits, the re-fitted prior's parameters
and digest, a soundness check (the reference's efficiency on real periods within a band
measured on development) and a decision rule written before validation: what a value of R1 and
R3 would recommend (keep `ctl`; adopt a broadened or re-fitted prior; stop the time-late
identification line on simulation).

### User Story 4 - How well Annex B describes real ships (Priority: P2)

From the derived tables of the development split: leg lengths, turn sizes and rates, speed
changes, wander, by vessel class, against Annex B's densities, with the evidence per period
under each.

**Acceptance**: a table and figures in the development record; no decision rests on it.

### Edge Cases

- A real track with no manoeuvre in 2 hours (common for merchant ships): kept, read as a held
  course split (R4).
- A manoeuvre the one-minute rate cannot resolve (a turn under about 2 minutes): its timing in
  the derived table carries ±60 s; the matching tolerance is at least 120 s.
- Course over ground from AIS is noisy at low speed: the derived table uses the interpolated
  positions, not COG.
- A target the ownship cannot keep within 25 km (fast vessels): the period is dropped and
  counted, by class.

## Requirements *(mandatory)*

- **FR-001**: Nothing here fetches, stores or uses real data until the owner has merged the
  constitution and SRD amendments in this PR.
- **FR-002**: The raw reports used are committed under `real/ais/` with source digests; the
  builder reads only those. Results, figures and the site name no vessel (no MMSI, name or call
  sign in any record or post), although the raw subset carries them.
- **FR-003**: The builder interpolates positions to 5-second rows with a smoothing spline whose
  residual sd is stated, and reports how much a one-minute rate shortens or blurs manoeuvres
  (on simulated Annex B tracks downsampled to one minute and rebuilt the same way: the
  derived-table error against the truth). If that check shows manoeuvres materially lost, the
  spec switches to a raw-rate source before registration.
- **FR-004**: The derived manoeuvre table comes from the real track alone (a declared
  segmentation of the interpolated positions, threshold fixed on development), so the reference
  told it is a reference *told this segmentation*; its fit cost is recorded per period.
- **FR-005**: Fresh simulation seeds for ownship, bearings and twins are claimed in
  `configs/seeds.json` at registration (`tma2-seeds next`); real splits are named by their hash
  rule and source file digests.
- **FR-006**: `ctl` runs unchanged (registered code and settings); any re-fitted prior is a
  separate system with its own digest.
- **FR-007**: Registration passes `tma2-reglint`; the decision record names every scored system
  before any validation result exists; paired ratios are reported with period counts, the median
  per-period ratio and shares twice as good and twice as bad (lessons of specs 016 to 019).
- **FR-008**: Two blog posts (kickoff, slides) and a critical write-up; a panel reviews the test
  record.

## Success Criteria *(mandatory)*

- **SC-001**: A derived real-track set of at least 1,000 two-hour periods in development and as
  many in test, across at least three vessel classes.
- **SC-002**: R1 to R3 reported with intervals on the test split, scored once.
- **SC-003**: The record says, by the registered rule, whether the time-late line should keep
  `ctl`, change its prior, or stop optimising on simulation.

## Risks

- **One-minute positions.** Turns of a minute or two are smeared; FR-003 measures it first.
- **Merchant traffic is easy.** Long straight legs flatter `ctl` (held course is where it is
  level with C″); vessel class and manoeuvre count are reported, and the sample is stratified
  so that manoeuvring periods are not swamped.
- **The reference is told a segmentation, not the truth.** Real tracks have no true manoeuvre
  times; a smooth course drift has no right answer in a piecewise model. R3's yardstick is
  labelled as told the derived table.
- **Real kinematics, simulated everything else.** Ownship, bearings and errors stay simulated:
  this tests the target model only, not the sensor.
- **Data host reachability.** The session container cannot reach NOAA's hosts; CI runners are
  expected to, and the first task checks it.
- **Provenance.** The tracks are real-world and public domain (CC0). The amendment states what
  is allowed: public-domain AIS reports, committed raw; nothing classified.

## Assumptions

- The owner's choice of "Real AIS tracks" (2026-12-03) covers the scope change; the
  amendments record it and are the owner's to merge.
- The owner allowed committing the raw public-domain reports (2026-12-03).
