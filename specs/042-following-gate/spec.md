# Feature Specification: a gate that follows the estimated errors, and a last look at "no manoeuvre"

**Feature Branch**: `042-following-gate` (developed on `claude/lucid-wright-y1xstj`)

**Created**: 2026-11-29

**Status**: Draft

**Input**: the owner's choice of option A after spec 041 (2026-11-29): one more classical step
on the cut control: a gate whose threshold follows the estimated bearing-error condition, and a
declaration that always considers "no manoeuvre"; registered with a clean-data cost it must stay
under. CPU only, nothing trained.

**SRD traceability**:
- §5 (references on the same rows, paired clustered statistics, fresh seeds), §7 (the plan's
  controls), Annex A and Annex B (steady-leg segmentation). No gate row: a registered study with
  a rule fixed beforehand.
- Spec 041 (the hardened cut control, its panel and its post-hoc grid), spec 040 (the split
  scan's null by error condition), spec 039 (the cut control), spec 016 (wild-bearing editing and
  the estimate of the correlated share).

**Owner decisions this spec implements**:
- 2026-11-29: option A after spec 041. Nothing is carried by this spec unless the owner says so;
  C″ stands.

**Standing of the systems**: C is frozen. The cut control (`cut-ctl`, spec 039) and the
hardened cut control (`cut-hard`, spec 041: margin 5, quiet probability 0.5) are unchanged and
scored beside. `headroom/hard.py` is not edited.

**Why this**: spec 041 halved the cut control's false manoeuvres on quiet targets under the
primary bearing-error condition (0.62 to 0.32 of engagements) for about 5% in range on
manoeuvring targets, and one quiet target in three is still not usable. Its panel named two
things not tried. A gate on a split scan removed nearly all false manoeuvres at one fixed
threshold (0.03) but cost 13% on clean data, where that threshold is ten times what the scan's
null needs. And two thirds of the remaining false moments carried two or more manoeuvres,
because the declaration compares each history only with the next and may never compare with "no
manoeuvre". This spec builds both and asks what they buy, what they cost, and where a threshold
that follows the row's own estimates cannot follow: errors the estimates do not see.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A usable false-manoeuvre rate on quiet targets (Priority: P1)

The owner wants to know how often the gated control declares a manoeuvre on a target that held
its course, under each kind of bearing error alone and under the mixes, beside the cut control
and the hardened one.

**Why this priority**: the false rate under bearing errors is what rules the control out.

**Independent Test**: on held-course engagements of a fresh seed, the share of engagements with
a declared manoeuvre at a scored moment, per system and condition, with engagement-bootstrap
intervals and the paired difference from the hardened control.

**Acceptance Scenarios**:

1. **Given** held-course engagements under the primary condition, **When** the three controls
   are read from the same searches, **Then** the record gives each false rate and the gated
   control's paired difference from the hardened one's.
2. **Given** the same engagements with clean bearings, outliers only, correlated errors only,
   slow bias only, and the primary mix without its outliers, **When** the controls are read,
   **Then** the same table is given per condition, including the conditions the gate's flags
   are expected not to see.

---

### User Story 2 - A cost that is bounded, not merely unproven (Priority: P1)

The owner wants to know what the gate costs where targets do manoeuvre, in range, course and
speed, under every condition in which it raises its threshold, with the cost shown to be under
a line.

**Why this priority**: spec 041's rule passed a cost it did not bound; this one must bound it.

**Independent Test**: on manoeuvring engagements of the fresh seed under each condition, the
gated control ÷ the cut control per engagement from the same searches; the upper interval limit
against the line.

**Acceptance Scenarios**:

1. **Given** manoeuvring engagements with clean bearings and under the primary condition,
   **When** the ratio is taken, **Then** its interval lies wholly below the registered line or
   the record says it does not.
2. **Given** the single-kind conditions, **When** the ratio is taken, **Then** the cost is
   stated for each, so that no cost is hidden in a condition the rule does not read.
3. **Given** the cost, **When** it is read, **Then** the median per-engagement ratio, the
   shares twice as bad and twice as good, and the reading by thirds of the range bound are
   beside the mean.

---

### User Story 3 - Each part's own effect (Priority: P2)

The owner wants to know what the gate does alone, what the last look at "no manoeuvre" does
alone, and what each flag (wild bearings edited, correlated share) contributes.

**Independent Test**: on the fresh seed, from the same searches: the cut control with the last
look only, with a one-level gate only, with the two-level gate under each flag alone, and the
registered combination.

**Acceptance Scenarios**:

1. **Given** the stored searches, **When** each part is applied alone, **Then** the record gives
   its false rates and costs in one table with the combination.
2. **Given** the flags, **When** the record is read, **Then** it states how often each fires
   under each condition, on quiet and on manoeuvring targets.

### Edge Cases

- A history too short for the scan: not gated, counted.
- A search whose path does not end with "no manoeuvre": declared as the cut control declares it,
  counted.
- A held-course split still holds a few engagements with a target change: left out by the truth
  and counted.
- The gate blocks every manoeuvre on a manoeuvring engagement: the estimate is the one-leg fit,
  scored as such.
- A condition whose errors the flags do not see (slow bias): reported as the limit it is.

## Requirements *(mandatory)*

### Functional Requirements

**The gated control**

- **FR-001**: `cut-ctl` and `cut-hard` are unchanged and read from the same searches as the
  gated control, so every difference is paired on one search.
- **FR-002**: The gate reads only what the cut control already computes at the row: the split
  scan's maximum over the whole history on edited bearings, the number of bearings edited out
  and the estimated correlated share. Its threshold takes one of two levels by those estimates.
  Nothing is trained, nothing reads the truth and nothing is told the condition.
- **FR-003**: After the declaration's walk, the declared history must beat the history with no
  manoeuvre by a margin of its own.
- **FR-004**: With no gate and no last look the code returns the cut control's declaration
  (tested).
- **FR-005**: Settings are chosen on spent seeds 321 and 375 by a rule written into the protocol
  before the single-kind development runs are read. The development grid on the clean and
  primary conditions had been looked at before the rule was written; the record says so.

**Scoring**

- **FR-010**: Held course: share of engagements and of scored moments with a declared
  manoeuvre; six conditions (clean, outliers, correlated, slow bias, primary, primary without
  outliers).
- **FR-011**: Manoeuvring: gated ÷ `cut-ctl` and gated ÷ `cut-hard` per engagement in range,
  course and speed under the same six conditions: mean with interval, median, shares twice as
  bad and twice as good, by thirds of the range bound.
- **FR-012**: Both halves of the trade in one currency: on held-course engagements, the error
  ratio gated ÷ `cut-ctl` beside the false rate.
- **FR-013**: Beside, on clean and primary manoeuvring data: the solve told the true manoeuvre
  times, C″ with the robust solve, C with edited bearings and the fine-tuned regressors, on the
  same rows as the three cut controls.
- **FR-014**: How often each flag fires, by condition, on quiet and manoeuvring targets; and
  each part alone (User Story 3).
- **FR-015**: Declared and true manoeuvres matched one to one for the three controls, with the
  matching's chance rate at each engagement's own rows.

**Protocol**

- **FR-020**: Estimands, the rule, the settings and forecasts are fixed in a decision record
  before fresh seed 376 is generated; it is scored once.
- **FR-021**: The rule. **Gain**: the gated control's held-course false rate under the primary
  condition lies wholly below the hardened control's (paired, engagement bootstrap). **Cost
  bounded**: the interval of gated ÷ `cut-ctl` in range lies wholly below 1.05 on clean and on
  primary manoeuvring data. Both: *gated preferred*. Gain without the bound: *gain, cost not
  bounded*. No gain: *hardened kept*. The rule's output is reported as its output.
- **FR-022**: Reported beside the rule, with forecasts, and not decided: every other condition's
  false rate and cost; the worst condition is named in the summary whichever it is.
- **FR-023**: Three reviewers given the records, not the conclusions; a write-up, a slides post
  and one page for the owner; AGENTS.md updated.

### Key Entities

- **Gated cut control** (`cut-gate`): the cut control's search with the following gate and the
  last look; one registered setting.
- **Flag**: the row's own estimate that the errors are not white (edited bearings, correlated
  share).
- **False manoeuvre**: a declared manoeuvre on an engagement whose target made no change.

## Success Criteria *(mandatory)*

- **SC-001**: The false rate on held course is stated for the three cut controls under six
  conditions with intervals.
- **SC-002**: The rule returns one of its three outcomes on the fresh seed and the record says
  which.
- **SC-003**: The cost on manoeuvring targets is stated under all six conditions, in range,
  course and speed.
- **SC-004**: Each part's separate effect and each flag's firing rate are stated.
- **SC-005**: The fresh seed is scored once; C, `cut-ctl` and `cut-hard` are unchanged.
- **SC-006**: The owner can read from one page whether the gated control is a real-time
  candidate and under which errors it is not.

## Assumptions

- Conditions are `configs/gc/conditions.json`: the central severities of spec 010's kinds, and
  one new mix, the primary condition without its outliers.
- About 300 engagements a condition separate rates of 0.32 and 0.10 and bound a 3% cost below
  5% only where the per-engagement spread is as on the spent seeds; a cost near 4% will read
  "not bounded".
- The search costs about 20 s an estimate; paths are computed on CI in shards and every
  declaration is read from them afterwards.
- The cost of an estimate is not this spec's question (spec 041 left it open; it stays open).
