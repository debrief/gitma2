# Spec 040, review 2 (method and code)

Read: spec, owner draft, E0, research, decision record, the four result records, and the code
named. Ran the three unit files (12 pass) and three small checks on fixture seed 316 and the
committed `rows-*.json.gz`. No file in the repository was edited; no seed ≥ 374 generated.

## Verdict: approve with findings (H4's outcome must be withdrawn; H1's wording narrowed)

## Findings, by severity

**1. Major: the bounded layer's lower-limit Jacobian has the wrong sign; H4's "rejected" is a
bug, not a result.** `src/tma2/headroom/variants.py:108-115`: the residual is `over − under`,
whose derivative in the value is positive in both branches (+1/(tol·lo) below the floor). The
code's `sign` is `−1/(tol·lo)` there. Checked against autograd: value 1.0, limits (2, 10): true
derivative +25, code −25; the upper branch is right. The layer's step is `−(JᵀJ+λD)⁻¹Jᵀr`
(`gls.py:109`), so once any iterate is under a floor (speed 1.54 m/s on any leg's check time;
first-row range 2 km, and the grid start begins at 1 km) the step pushes further under, the
candidate cost rises, every trial is rejected and λ runs to 1e12. That is exactly "traps the
damped solve, harm rising with stiffness, truth inside every limit". On five fixture items a
speed floor at 1.3 × the fitted speed gave 1.10, 0.43, 1.25, 1.29, 1.28 (stiff) and 1.03, 0.74,
0.99, 1.02, 1.06 (soft); the ceiling worked every time. The unit test
(`tests/unit/test_headroom_variants.py:85-111`) exercises the ceiling only. Consequences:
T-bounds 1.326, T-bounds-soft 1.042 and T-det-bounds are not measurements of limits; the
decision record's "known limit" misdiagnosed a defect; the summary's "not worth pursuing: hard
limits" has no support. H4 is untested. The code is bound, so record and re-run on spent seeds
under a new registration; do not repair in place.

**2. Major: E1's reading point mixes "not yet" with "undetectable", and it moves U off the
line.** `sl_e1.py:118-121` reads each change at the last scored row by which it had begun,
however recent. From the committed rows (clean): of 271 undetectable misses, 92 had under 5 min
of bearings after the change's end, 40 were still in progress, and 74 are detectable on the
whole window. Restricted to misses with at least 5 min after the end, U = 0.536 (n 334), not
0.627. "Undecided, leaning yes" should read "undecided; about half once recency is removed".
The registered rule's output (undecided) stands.

**3. Moderate: H5's threshold is a single-omission cost applied jointly.** T-det
(`variants.py:48-51`) drops every change under 25 at once; costs were computed with all others
held (`omit.py:113-114`). Spec 017 showed these are not additive. 1.206 measures "drop all weak
changes together, hard", with median 1.00: a tail. Also the change dropped is often merely
recent (finding 2). Missing control: drop one weak change at a time; T-det at the whole-window
cost.

**4. Moderate: E2's "achievable" is weaker than it reads.** (a) One window per engagement,
ending at the last row (`scannull.py:54`): a detector running at every row has a far higher
per-engagement false-alarm rate. (b) T* = 180 is a known-time, two-knot oracle refit cost on
MAN2; the scan is a 2-dof one-leg statistic on other ranges. On 12–40 min windows the share of
changes still over T* was not measured, so "achievable on every window" has no power side.
(c) The χ²₂ claim holds only for the first split of a one-leg fit; fine as stated.

**5. Moderate: units mismatch under the primary condition.** The 115 threshold is the *edited*
scan's null; E1's `plain` cost uses unedited bearings (`omit.py:122,129`). The unedited null was
132 (dev), 129 (test). Primary "detectable" shares and T-det primary are biased toward
detectable. Not a decided number.

**6. Moderate: matching under mismatch.** `_found` (`sl_e1.py:62-64`) is not one-to-one, and on
held course C″ declares 3.0 false transitions per scored row under the primary condition
(held-tables). Chance overlap with a ±120 s window is then substantial: C″'s primary miss rate
(0.437) is understated and "of detectable, missed 0.264" is a lower limit. The summary's item 1
leans on it.

**7. Minor: a failed solve is read as "not begun".** `omit.py:126` writes None for a
non-finite difference; `sl_e1.py:118` then silently falls back to an earlier scored row or
drops the change; `sl_costs.py:32` keeps it as NOT_BEGUN. Count them in the record.

**8. Minor: negative costs** (7, 13) are local minima of the reduced or full solve (the full
model nests the reduced one; the speed-prior row is excluded from `_chi2`, `omit.py:48-50`,
which is correct for nesting). Floors are fine; the count says the cost has solver noise of
unknown size near 25.

**9. Minor: the research note and the code disagree on the edit.** R4 says wild bearings are
edited "on the one-leg residuals"; `scan.py:76-77` edits raw bearings against a running median
before the fit. Harmless here; correct the note.

**10. Minor: `sl_e2held.py`** selects held engagements from `scannull-off-*` only and reports
"any declaration at any scored row"; fine. `alter()`: no off-by-one found; the shift's begun
rule is as registered; a negative shift plants a knot before a change that has not begun, so
−120 and +120 are different faults (the asymmetry 1.50 / 1.35 is that).

## What I checked and found sound

- E1 is causal in the cut-off (`oracle_inputs(…, k, …)`, knots ≤ k only); the robust whitener is
  fitted on the full structure and shared by all omissions (`omit.py:119-120`).
- The scan reads no truth (isolation test); columns and projection are right; `solve_batch`'s
  `upto = n` is a count; `window()` slices consistently.
- `ownship_turn_mask`: ownship turns are 9–29° a row on fixture data, so 2° catches them; it
  flagged 11–41 rows per engagement.
- Jitter is drawn identically at every scored row of an engagement; costs keyed by ordinal and
  row raise when absent.
- Bootstraps resample engagements; `sl_rules.py` applies the rules as written.

## Estimands and alternative explanations

- H1: right estimand, wrong reading point (2); also conditional on the other changes told.
- H3: a uniform shift is not a detector's error; jitter 60 s (1.089) is the nearer reading and
  agrees. The chord absorbs timing (E0), so "a minute costs 8%" is a property of this solve.
- "Length 60 s better than truth (0.924)" may be the chord fitting an arc worse than a shorter
  chord; untested, do not explain it.
- Summary item 3 ("a detector that declares only what it can prove sits at 1.2 × told-truth")
  rests on finding 3 and is not shown.

## Missing controls

Limits with a correct Jacobian, plus a both-branch finite-difference test; U by time since the
change; one-at-a-time omission; the scan's power on short windows and its null as a running
maximum; one-to-one matching with a chance-overlap rate from held-course declarations.
