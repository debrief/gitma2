# Research: harden the cut control

**R1. What the cut control already does.** `timelate.carry.solve_ctl` already edits wild
bearings, estimates the correlated share of the error and widens σ when the share is at least
0.2, searches under two priors and declares at margin 1 with quiet probability 0.01. So the
spec's "editing and an effective sd" are in place; what is open is the declaration itself.

**R2. Opening the declaration.** The search ends in an elimination path: the best history, then
the best with one manoeuvre fewer, down to none. The declaration walks the path while removing
a manoeuvre costs less than the margin in log evidence. Storing the path makes every margin and
quiet probability a read-out of one search. A gate is added: no manoeuvre is declared unless a
split scan (spec 040's, on edited bearings) reaches a threshold on a named window. Alternatives
not taken now: re-searching under an inflated σ (a second search per setting; a margin scales
evidence differences to much the same effect), a per-manoeuvre local scan (a second design if
the global gate fails).

**R3. The grid and the selection rule, fixed before the development runs are read.**
Margins 1, 2, 3, 5, 8, 12, 20; quiet probabilities 0.01, 0.1, 0.3, 0.5; gates none, 12 min at
25 and 40, 20 min at 40, whole history at 60 and 115 (from spec 040's null: 30 and 47 are the
primary-condition 95th percentiles at 12 and 20 minutes, 113 on the whole history). 7 × 4 × 6 =
168 settings. Rule (FR-003): among settings whose range error on manoeuvring engagements,
hardened ÷ unhardened as a geometric mean over engagements, is at most 1.05 on clean and on
primary data, take the lowest false-declaration rate on held course under the primary
condition; ties go to the smaller margin, then the smaller quiet probability, then no gate.

**R4. Cheaper searches.** A warm start hands each scored moment the history declared at the
previous one; one prior halves the searches. First local timing: 15 s full, 11 s warm, 9.5 s
warm with one prior (a shared machine; to be measured on CI). The elimination path and its
refits are a fixed cost the search settings do not touch.

**R5. Matching (spec 040's panel).** Declared and true manoeuvres are matched one to one by
time (greedy on the nearest midpoint within 120 s). The chance-overlap rate is the share of
true changes that a held-course engagement's declarations, laid over a manoeuvring engagement's
change times, would "find".

**R6. Sample size.** Unhardened false-declaration rate 0.62 under the primary condition on 300
engagements has a standard error of 0.028; a paired difference of 8 points is about two
standard errors.
