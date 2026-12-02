# Spec 047 development: ambiguity report and ownship advice

Development only, on spent seeds; no registration, no fresh seed. Nothing trained, CPU only.

## 1. The ambiguity report (`report/`)

Read offline from spec 046's stored `run14` records (`scripts/research/amb_report.py`): fit on
spec 046's fit run (seed 340, Annex B, 48 periods), read on its check run (seed 341, 48), its
validation (seed 380, 96) and test (seed 381, 400), all spent. An alternative is a pooled
candidate that is not the declared history (120 s, edge-aware); the flag fires where an
alternative within the evidence margin differs from the declared track by more than the range
or course line at some scored row. Lines chosen on the fit run: margin 2, range ratio 1.05,
course 45 degrees (the range line fires almost whenever an alternative is in the margin).

Declared history right, flagged against unflagged, Annex B, controls flagging the same share:

| run | n | share | flag diff [95%] | evidence gap | spec 046 probability |
|---|---|---|---|---|---|
| fit (340) | 48 | 0.40 | −0.67 | −0.50 | −0.76 |
| check (341) | 48 | 0.33 | −0.31 [−0.59, −0.03] | −0.31 | −0.50 |
| validation (380) | 96 | 0.42 | −0.45 [−0.64, −0.27] | −0.45 | −0.49 |
| test (381) | 400 | 0.31 | −0.34 [−0.44, −0.24] | −0.31 | −0.34 |

- The flag is informative, but it is no better than the evidence gap alone and worse than or
  level with spec 046's probability on every run (SC-001 not met at development).
- The alternatives do not bracket the truth: on flagged periods the truth's log range lies
  between the declared track and the alternatives on 0.31 to 0.37 of rows (0.46 on the fit run).
- The union of the alternatives' intervals covers less than spec 046's stated interval on
  flagged periods (0.84 to 0.92 against 0.92 to 0.98), at about 0.78 of its width (SC-002 not met).

## 2. Ownship advice (`advice/`)

CI run 46859912529 (`configs/timelate/runs/tl-v-dev.json`, plan `tl-v-dev.json`, runner
`run15`): spent seed 341, periods 192 to 239, four splits; 42 of 48 periods decided per split
(6 too short for 20 min of history and 20 min after). At the history's last row, `ctl` runs;
each of nine legs (hold, turns of ±30 to ±120 degrees at the engagement's turn rate, then held
course for 20 min) is scored by the Box and Hill discrimination between the pooled candidates
(spec 046's frozen temperature) plus the declared track's range ghosts (λ 0.8, 1.25). Every
policy's leg is then simulated with the same bearing noise and dropouts, and `ctl` runs again on
history plus leg. Ratio = policy's range error ÷ the advice's, at the leg's end (> 1: advice
better), geometric mean of per-period ratios with a period bootstrap.

| split | lead-lag ÷ advice | same size, lead-lag's side ÷ advice | hold ÷ advice (with hold) | random ÷ advice |
|---|---|---|---|---|
| Annex B | 0.70 [0.43, 1.12] | 0.69 [0.55, 0.84] | 0.80 [0.48, 1.43] | 1.05 [0.64, 1.78] |
| shifted prior | 1.13 [0.82, 1.55] | 0.93 [0.77, 1.15] | 1.33 [0.84, 2.19] | 1.07 [0.79, 1.51] |
| correlated | 0.95 [0.68, 1.41] | 1.06 [0.91, 1.29] | 1.35 [0.96, 1.99] | 1.12 [0.80, 1.59] |
| outliers 2% | 1.02 [0.63, 1.67] | 0.76 [0.55, 1.00] | 1.13 [0.68, 2.05] | 1.23 [0.72, 2.30] |

Median range error at the leg's end, Annex B: advice 0.083, hold 0.034, scripted 0.041,
lead-lag 0.037, random 0.055. The per-period median ratios in the table lie between 0.80 and 1.04.

- **The advice beats nothing.** SC-003 (advice ÷ lead-lag wholly above 1) and SC-004 (above
  hold) are not met on any split; on Annex B the point estimates favour every control.
- **Where it turns the other way, it turns the wrong way (Annex B).** ~~The advice picks
  lead-lag's side in 5% of periods (12% shifted).~~ [Corrected 2026-12-02 after review: the 5%
  counted identical legs, same side and 60°. The advice is on lead-lag's side in 0.52 of periods
  on Annex B (0.62 shifted, 0.67 correlated, 0.52 outliers), as chance would give.] At the
  advice's own turn size, lead-lag's side is better on Annex B (0.69 [0.55, 0.84]); not separated
  with outliers (0.76 [0.55, 1.00]), shifted (0.93) or correlated (1.06).
- **Over the leg's rows** (each period's median range error over the 240 rows, not registered),
  hold ÷ advice is 1.39 [1.002, 1.96] shifted and 1.41 [1.04, 2.02] correlated: there the advice
  beats holding course. At the leg's end it does not.
- **It prefers the biggest turn.** ±120 degrees in half the periods: the discrimination
  grows with the turn, and nothing in the score charges for what a turn does to `ctl`.
- **Turning costs the declaration.** On Annex B the continued history is declared right in 0.64
  of periods after the advice's turn, 0.69 to 0.71 after lead-lag or a random turn, 0.81 after
  holding and 0.86 on the scripted leg. A fresh ownship turn is where `ctl` can invent a target
  manoeuvre (note 16's ghosts manoeuvre at every ownship turn), so a leg that separates the
  candidates in bearing also opens new histories. Untested as a cause.
- Under the shifted prior and correlated errors, where the history is right in under half the
  periods, turning of any kind helps against holding (lead-lag ÷ hold 0.82 and 0.73 at the end;
  0.67 over the leg on the shifted split): the advice is ahead of hold there with intervals
  touching 1.

Limits: 42 periods a split, one seed; the scripted leg is the generator's own ownship plan; no
bearings are lost in the turn (the demonstrator's owner rule is not applied here); the advice
scores candidates carried on at constant velocity, so it cannot see that the target may
manoeuvre during the leg.

## After review (spec 048's reviewers, 2026-12-02)

- A candidate mechanism for the declaration's drop after a turn: C″, which seeds `ctl`'s search,
  vetoes a target transition only at the first ownship turn in the period
  (`points.fixed_points`), so the advised turn gets no veto. Untested.
- The decision falls after the whole history, when most Annex B periods already hold an ownship
  turn (decision-row error 0.02 to 0.03 for every policy): little left for advice to gain.
- The leg's bearings are white noise under every split; the correlated and outlier splits test
  the history's errors only. The Annex B, correlated and outlier splits are one set of
  engagements.
