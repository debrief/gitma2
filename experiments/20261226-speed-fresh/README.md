# A speed hint to 5%: the fresh-seed check (spec 055, fourth check)

Test record of the registration in `experiments/20261226-speed-decision/` (plan
`configs/speed/fresh-417.json`, never edited). Seed 417, 1,000 periods, scored once. CI run
51963385531, results branch `results/speed-fresh-417-51963385531` (shards and the reader's
output; `tables.md` and `summary.json` here are copies of its `read/` folder). Nothing trained,
nothing spent.

The hint is a Gaussian term on the log of the target's starting speed (sd 5%, drawn honestly at
5% about the truth) in the fit and evidence of every history of the display's splitter.

## Rules, written first

| rule | split | periods | bearings only ÷ with the hint, range | holds |
|---|---|---|---|---|
| S1 speed to 5% | turning targets, bearings lost | 400 | 1.500 [1.326, 1.696] | yes |
| S2 speed to 5% and its change to 2% | the same | 400 | 1.680 [1.489, 1.907] | yes |
| S3 speed to 5% | all four bearing errors | 200 | 1.316 [1.131, 1.534] | yes |
| N1 speed to 5%, no harm (above 0.90) | steady targets, bearings lost | 200 | 1.409 [1.209, 1.665] | yes |

**Outcome by the rule (S1 and N1): the speed hint holds.** Median range error on turning targets
6.0% bearings only, 3.4% with the speed, 3.0% with its change as well; drifting errors (reported)
11.5% to 7.1%, 1.39 [1.19, 1.63].

## Critical reading

- Smaller than development: 1.50 against 1.71 (S1), 1.68 against 2.05 (S2), 1.32 against 1.48
  (S3). The development figures were inside their own intervals but at the flattering end.
- A tail more than a typical gain: median per-period ratio 1.30 (S1), 1.15 (S3); 34% of periods
  twice as good, **14% twice as bad** with the hint. The losses are not flagged.
- The fit told the true turns gains too (1.37), so it is information, not a search repair.
- Largest where the period has no ownship turn (2.72 [1.81, 4.18], 38 periods; steady targets
  3.79, 22 periods); with an ownship turn 1.41 and 1.25.
- Development said a single speed "gains nothing" where the target changes speed. Fresh: 1.28
  [1.05, 1.56] (18% twice as bad) against 1.65 where it holds speed. Smaller, not nothing.
  With the change known as well, 1.73 there.
- Development said nothing on steady targets (1.12, 60 periods). Fresh: 1.41. The development
  null was a small sample.
- The speed-change ratio raises invented turns under drifting errors (38 to 61
  invented turns over 200 periods) and under all four errors (160 to 171), and more periods are
  given a turn.
- Not tested here: a hint that is wrong (30% out stated as 10% cost 0.76 in development); a
  biased acoustic speed; real ship tracks (development: no gain, 1.02, 57 periods); busier
  targets (development: 1.06, not shown); `ctl`; clean bearings without loss.
- The hint is on the starting speed, as the simulator's truth states it. Speed through the water
  from an acoustic tool is not speed over the ground; no current is simulated.
- Nothing is built: the page's JavaScript splitter has no speed input.
