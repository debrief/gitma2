# Ghost study: is the range ambiguity the "ghost family"? (2026-12-01)

Development work on **spent seed 341** (spec 016's test seed), following research note 16
(`docs/research/16-time-late-literature.md`), option A chosen by the owner on 2026-12-01.
Nothing is registered, no fresh seed, nothing trained. A development run rules out large
effects, not small ones. Every number below is in `tables.md`, which is generated.

## The question

Note 16 derived that the bearings from an ownship O to a target T are reproduced exactly by
the ghost G = O + λ(T − O) at λ times the range, which has the target's manoeuvres and one
more at every ownship turn with velocity step (1 − λ)Δv_O. With a free number of manoeuvres
the bearings then do not fix range; the manoeuvre prior does. The note asked whether this is
what makes the standing control's histories and ranges wrong, and set a stop rule: if the
share of invented manoeuvres at ownship turns is within the chance rate plus about a fifth,
drop the ghost-aware declaration and the range-scale profile.

## A1. Ghosts exist in the arc model, and Annex B's prior prices them out

`scripts/research/ghost_arc.py` on Annex B periods 0 to 39 (37 with an ownship turn). The
track's mean range is held at λ times the truth's.

- **The arc model expresses the ghost.** Fitted to noise-free bearings, the ghost's structure
  (the truth's manoeuvres and one at each ownship turn) costs under 1 unit of χ² for λ from
  0.5 to 1.5 (median 0.0 to 0.8), although ownship turns take time. On the period's own
  noisy bearings the ghost fits as well as the truth (median cost difference 1 to 4).
- **The prior is what excludes it.** The ghost's log prior is about 43 below the truth's at
  every λ: about 22 per extra manoeuvre (median 22.5, quartiles 20.3 to 26.5), before any
  Occam volume (about +6 each). This agrees with the project's recorded price.
- **Inside the true structure the bearings do fix range.** Holding the truth's manoeuvres
  and moving the range costs 6 in χ² at λ = 0.9, 26 at 0.8, 95 at 0.7 (medians; wide
  spread). So the posterior over range is a narrow core from the bearings with a plateau
  about 40 nats down. The plateau carries no weight under Annex B's prior.

## A2. The audit: ghosts are a small minority of the control's errors

`scripts/research/ghost_audit.py` on spec 016's test record
(`experiments/20261114-tl4/`): the history `ctl` declared, refitted from five starts, on the
first 400 Annex B, 400 busier-target and 300 held-course periods.

| Split | Invented manoeuvres | At an ownship turn (within 120 s) | Expected by chance | z | Periods with the ghost's signature | Their share of summed range error |
| --- | --- | --- | --- | --- | --- | --- |
| Annex B | 80 | 19 (0.24) | 14.4 (0.18) | 1.4 | 6 of 400 | 0.04 |
| Busier targets | 183 | 50 (0.27) | 33.2 (0.18) | 3.3 | 30 of 400 | 0.11 |
| Held course | 32 | 8 (0.25) | 5.6 (0.17) | 1.1 | 3 of 300 | 0.02 |
| Held course, spec 015's search | 174 | 40 (0.23) | 30.4 (0.17) | 2.0 | 13 of 300 | 0.04 |

- On Annex B and held-course targets the excess at ownship turns is not separated from
  chance. On busier targets it is (50 against 33), and there the invented manoeuvres have
  the ghost's direction: the cosine between their velocity step and (1 − λ)Δv_O has median
  0.82, above 0.7 in 31 of 50 and below −0.7 in 3. So the mechanism is real, and it is
  small: about 30 periods in 400, a tenth of the summed error.
- **By the stop rule in note 16 the ghost-aware declaration and the range-scale profile are
  dropped**: 0.24 to 0.27 against a chance rate of 0.17 to 0.18.
- **Misses dominate, and they are not at ownship turns.** Annex B: 239 missed against 80
  invented; busier targets 666 against 183. Missed manoeuvres are near an ownship turn as
  often as any true manoeuvre is (0.19 against 0.18; 0.21 against 0.18).
- **The number of ownship turns in the period decides range**, as classical observability
  says: median absolute log range error 0.55 with no ownship turn in the period (about one
  period in ten), 0.17 with one, 0.035 with two (Annex B; busier targets 0.65, 0.19,
  0.094). That is the largest effect in these tables and it is not new: it is why joining
  periods (spec 025) and a carried prior (specs 028 to 032) help.

## What this does and does not show

- The derivation in note 16 is right, and it is not the explanation of the control's
  errors. The note's sentence "range is fixed by what the manoeuvre prior charges" is true
  of the ghost family and misleading as a summary: under Annex B's prior the price is so
  high that range is, in practice, fixed by the bearings inside each history.
- The ghost signature under the shifted prior suggests one cheap flag (a declared manoeuvre
  at an ownship turn whose step lies along (1 − λ)Δv_O), worth about a tenth of the error
  on busier targets at most. Not pursued.
- Limits: one spent seed; the declared history was refitted here, not read from the run
  (the record stores times and kinds, not parameters), on the plain bearings; "near" is a
  120 s tolerance; the chance rate assumes invented manoeuvres would otherwise fall
  uniformly in time; mismatch splits (wild bearings, correlated errors) were not audited.
- Run where torch could not be installed, so `ghost_common.py` repeats the period cut; it
  reproduces the record's true manoeuvre times on every period used.

Scripts: `scripts/research/ghost_{common,arc,arc_summary,audit,audit_summary}.py`.
