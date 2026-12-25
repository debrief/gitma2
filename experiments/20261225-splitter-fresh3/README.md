# Spec 055, third check: three search starts (seed 415, scored once)

Decision record: `experiments/20261225-splitter-decision3/`. Plan `configs/split/fresh-415.json`
(never edited). CI run 51825455772, results branch `results/splitter-fresh-415-51825455772`.
Tables: `tables.md`; every figure: `summary.json`.

## Outcome by the registered rule

**Three search starts do not replace the display's setting.** W1 fails.

| rule | reading | holds |
|---|---|---|
| W1: bearings lost, standing ÷ three starts wholly above 1.00 | 0.994 [0.961, 1.030] | no |
| W2: clean, standing ÷ three starts wholly above 0.97 | 1.016 [0.987, 1.047] | yes |
| W3: steady targets given a turn, three starts minus standing wholly below 0.02 | -0.003 [-0.013, 0.007] | yes |

The standing setting ("search+net, tuned") passes G1, G2 and F1 again (old splitter ÷ it 5.8 and
5.3; steady targets given a turn 0.040 [0.022, 0.060] with bearings lost, 0 of 150 clean).

## Size

- Median per-period ratio 1.00 on every split. Three starts is better in 14 to 15% of periods,
  twice as good in 2 to 3%, twice as bad in 1 to 3%.
- Turns found: 805 against 802 of 1,159 (bearings lost), 836 against 831 (clean); invented 108
  against 106 and 84 against 83.
- Busier targets (100 periods): 1.06 [0.991, 1.155] in range; all four errors 0.97 [0.88, 1.07].
- Real AIS targets (126 used periods, reported only): 0.96 [0.913, 1.011] and 0.97, with more
  invented turns (264 against 256).
- "One and three starts" pooled: 1.00 everywhere.
- Search time, median seconds a period: 3.8 to 4.0 for one start, 10.0 for three (2.5 times).
- Both sit at 1.4 to 1.65 times the fit told the true turns, as before.

## What this says

The development lead (1.04 to 1.09 on used seed 413) did not repeat: 0.99 and 1.02 here. The
search's starting points are not what limits the splitter. This agrees with the earlier findings
that the search reaches the evidence of the true history and that the evidence is the limit.

## Departures and limits

- The plan asked for 600 periods on each Annex B split; the pack of 1,350 engagements holds 583
  usable periods, so both read 583. The read used a copy of the plan with that count; the
  registered plan is unchanged. The real splits hold 126 of 130.
- The forecast (W1 holds narrowly) was wrong.
- One seed; a gain under about 3% with bearings lost is not excluded.
- The display was not changed.
