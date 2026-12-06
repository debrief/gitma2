# Feature Specification: an ambiguity report and ownship advice for the time-late control

**Feature Branch**: `claude/project-thread-rc8fca`
**Created**: 2026-12-02
**Status**: Closed at development (owner 2026-12-02); record `experiments/20261202-amb-dev/`
**Input**: Owner's time-late programme, step (d) "an ambiguity report and ownship advice" (2026-11-30;
chosen 2026-12-02 after step (c) was scored and reviewed). Research note 16 (PR 70: rank 10, Box and
Hill's discrimination criterion; the ghost family G = O + λ(T − O) and its audit on spent seed 341).
SRD §1 (an estimate with its uncertainty), constitution (controls registered first).

## Background

`ctl` declares one history of manoeuvres. Where the bearings do not separate it from another, it
says nothing about it. What is known:

- **Ambiguity is common.** Of `ctl`'s wrong declared histories, about 0.44 are "ambiguous" at an
  evidence threshold of 3 (spec 015), and the share turns on the threshold (0.11 / 0.44 / 0.66 at
  1 / 3 / 5). On spec 046's test seed the declared history was right 0.79 of the time with one true
  manoeuvre and 0.55 with three or more.
- **Probabilities alone did not help.** Spec 046's history probability, at one temperature, was
  flat across manoeuvre counts and failed the spec's own ±0.05 criterion. Its intervals covered
  0.83 to 0.89 where the declared history was wrong.
- **Ghosts are real but not the main story.** Note 16's ghost family exists in the arc model,
  but on seed 341 invented manoeuvres sit at ownship turns barely more often than chance (0.24
  against 0.18), and misses dominate (`experiments/20261201-ghost-dev/`).
- **Ownship geometry decides range.** The number of ownship turns in a period decides range more
  than anything the search does (note 16 addendum; specs 025, 029, 032). No study has yet steered
  the ownship.

The operator needs two things the control does not give: which alternative histories the bearings
cannot rule out, and what difference they make to the track (the ambiguity report); and which
ownship manoeuvre over the next minutes would best tell them apart (the advice).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The ambiguity report (Priority: P1)

For each period `ctl` states, beside its declared history, the alternatives it cannot rule out:
each candidate within a fixed evidence margin of the declared one, with the time and kind of every
manoeuvre on which the two differ, the largest range ratio and course difference between their
tracks over the period, and where in time the bearings separated them (the running Box–Hill
discrimination between their predicted bearings). A period is flagged "ambiguous" when such an
alternative exists and its track differs materially (a range ratio over a fixed line or a course
difference over a fixed angle at any moment).

**Acceptance**: on spent seeds the flag uses no truth, and it is scored by what it would warn of:
the share of periods flagged; the declared history's rate of being right and its median range
error flagged and not; the share of the truth inside the envelope of the reported alternatives
(the truth's track within the alternatives' range envelope at each moment) flagged and not. The
flag beats the controls named in FR-006 at a matched share flagged.

### User Story 2 - Ownship advice, scored in simulation (Priority: P1)

At a decision time inside a period, given the bearings so far, `ctl`'s candidates are carried
forward under each of a fixed menu of ownship legs for the next L minutes (hold, and turns of fixed
size to either side, at the ownship's speed). The advice is the leg that best separates the
declared history from its alternatives (the expected Box–Hill discrimination over the leg, weighted
by the candidates' probabilities), with the range information of the declared track as the tie
break. The engagement is then continued under each policy with the target's true track and
bearings drawn with common random numbers, `ctl` is run on the whole span, and the policies are
compared.

**Acceptance**: on the same periods and the same bearing noise, `ctl`'s range error at the end of
the span and over the span after the decision, and the declared history's rate of being right, are
compared for the advice against: hold; the period's own scripted ownship leg; a fixed lead-lag rule
(turn so that the ownship crosses the line of sight behind the target, one fixed size); and a
random menu leg. For the comparison with lead-lag and the random leg the advice chooses among turns
only (one turn each: matched manoeuvre count); with hold in the menu it is compared with hold, and the advice must beat the lead-lag rule (the operational rule it must
displace) by a margin stated in the registration.

### User Story 3 - What the report and advice cannot do (Priority: P2)

Under spec 016's mismatches (busier targets, correlated errors, outliers) the report's flag and the
advice are scored with the same readings and no criterion; the record says where they fail.

**Acceptance**: the readings by mismatch split in the record, and the share of periods where the
advice chose hold.

### Edge Cases

- One candidate only: the report states "no alternative within the margin" and the advice falls
  back to the range information of the declared track.
- An alternative identical to the declared history within the matching tolerance (`same_history`,
  120 s, edge-aware): not reported as an alternative.
- A menu leg that would close the target inside a minimum range or that crosses the target's track:
  removed from the menu for that period.
- Bearings lost in and after an ownship turn (the demonstrator's default, owner 2026-11-22): the
  main readings keep all bearings, as the time-late splits do; a reading with turn loss is reported
  beside.
- The target manoeuvres during the advised leg: kept; this is what the advice must cope with.
  Results are read by whether it did.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Per period, the list of alternatives within an evidence margin (fixed on development
  data) of the declared history, each with its differing manoeuvres, track differences and running
  discrimination; `ctl`'s track and declared history are unchanged (asserted).
- **FR-002**: The ambiguity flag reads only bearings, ownship and `ctl`'s candidates; its lines
  (evidence margin, range ratio, course difference) are fixed on spent seeds.
- **FR-003**: The advice: a fixed menu of legs (hold; turns of fixed sizes to each side), length L,
  scored by expected discrimination between the candidates' predicted bearings at the stated
  bearing sd, with the declared track's range information as the tie break; a turn-only variant
  (one turn, as lead-lag makes) for the matched comparison.
- **FR-004**: A continuation simulator: from the decision row the ownship follows the chosen leg at
  the generator's turn rate; the target follows its true track; bearings are drawn from a stream
  seeded by (seed, ordinal) so that every policy sees the same noise draws at each row. With the
  scripted policy it reproduces the period's own bearings up to the noise stream (asserted).
- **FR-005**: Policies compared: advice, hold, the scripted leg, lead-lag, random menu leg; each
  scored by `ctl` on the whole span, at the end and over the rows after the decision, in range,
  course and speed, with the declared history's rate of being right; paired per period with period
  bootstrap intervals, the median per-period ratio and the shares twice as good and twice as bad.
- **FR-006**: Controls for the flag: the evidence gap alone (no track difference); spec 046's
  stated history probability under one half; the number of ownship turns in the period; each at
  the flag's share flagged.
- **FR-007**: Readings by thirds of the bound, by the number of true manoeuvres (0, 1, 2, 3 or
  more) and by split; period and row counts beside every figure.
- **FR-008**: Development on spent seeds only; a registered comparison on fresh seeds (validation
  and test from 382) only if the owner chooses it after development, with registration file and
  lint before any result and criteria stated so the burden of proof is on the claim.
- **FR-009**: Nothing trained; CPU only.

### Key Entities

- **Alternative**: a candidate history within the margin, its differences from the declared one and
  its running discrimination.
- **Ambiguity flag**: per period, flagged or not, and why.
- **Advice**: per decision, the chosen leg, its expected discrimination and that of every menu leg.
- **Continuation**: a period extended under one policy, with its bearings and `ctl`'s result.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Flagged periods have a lower rate of the declared history being right than unflagged
  ones, with the difference's interval wholly below zero on Annex B data, and the flag does better
  than each control in FR-006 at the same share flagged.
- **SC-002**: The truth lies inside the reported alternatives' range envelope on a larger share of
  flagged periods than the declared track's own 90% interval (spec 046) gives there.
- **SC-003**: The turn-only advice beats the lead-lag rule at matched manoeuvre count: `ctl`'s end-of-span
  range error, lead-lag ÷ advice, with its period-bootstrap interval wholly above 1 on Annex B data.
- **SC-004**: The advice beats hold (an interval wholly above 1), or the record says the menu has no
  information to give.
- **SC-005**: Mismatch splits reported with the same readings; no criterion passes or fails on them.

## Assumptions

- `ctl` stays as it is; the report and the advice are read-outs of its candidates.
- The decision time and leg length are fixed on development data (expected: decision at least 30
  minutes into the period, L of 15 to 20 minutes); one decision per period.
- The ownship's speed is held; only course changes are in the menu.
- Development on spent seeds 340 and 341 (ordinals beyond those of specs 044 to 046); the
  continuation's noise stream is its own, so spent periods give fresh bearings after the decision.
- The target's motion does not react to the ownship (as in the generator).
- A registered study, if the owner chooses one, uses seeds from 382.
