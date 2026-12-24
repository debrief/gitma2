# Drifting bearing errors and the leg splitter (development, 2026-12-24)

Owner 2026-12-24: "Handle drifting bearing errors" (no training, no Modal). Development on used
seed 413 and used real periods; nothing registered, no fresh seed. Scripts
`scripts/research/drift_dev.py` (runs) and `drift_read.py` (this folder's `tables.md` and
`summary.json`). Run locally on one CPU family; the splitter here is the display's setting
(search, the network's fits in the pool, weight 0.2, fewest turns within a score of 1).

## The question

The second fresh check (`../20261223-splitter-fresh2/`) read 12 to 13% median range error under
correlated ("drifting") bearing error alone (half the variance correlated over 60 s), against
about 4% clean, for the new splitter and `ctl` alike. Is that a splitter fault with a remedy?

## What was compared

The same periods, the same search, four ways of treating the errors:

* **plain**: wild bearings edited out, nothing else;
* **wide**: what the splitter does today: the stated sd widened where the bearings' second
  differences show correlated error (spec 016's estimate, `corr.effective`);
* **white**: the bearings whitened for the estimated first-order error (spec 045's model);
* **oracle**: whitened with the condition's true share and time. A reading, never a system.

Beside each: the fit told the true turns, and each true turn's detectability (the rise in that
treatment's χ² when the turn is left out; 25 or more is called detectable).

## Readings

1. **Most of the loss is information, not the splitter.** In the second check's stored results,
   on the same 80 engagements, the fit told the true turns goes from 1.9% to 7.6% (3.7 times)
   and `ctl` from 3.6% to 13% (2.9 times). The white-noise equivalent of this error for anything
   slow is an sd 3.5 times larger, which is that factor. Only half the true turns stay detectable
   (69 of 137 by the true model, against 104 of 137 clean).
2. **The widening already in place is the remedy, and it works.** Without it (plain) the splitter
   invents 92 turns in 80 periods and is 1.33 [1.06, 1.69] worse in range; on steady targets it
   gives 80% of periods a turn (wide: 3%) and is 2.30 [1.80, 2.94] worse.
3. **Whitening adds nothing shown, even with the true error model.** Drifting errors, 80 periods,
   wide ÷ white 1.08 [0.90, 1.32] and wide ÷ oracle 0.99 [0.84, 1.19] in range (medians 1.00 and
   1.01); steady targets 0.92 and 0.96. The oracle finds ten more turns (79 against 69 of 137; 60
   of 69 detectable ones against 52 of 68) with no gain in range, course or speed. This repeats
   spec 045's result for `ctl` on other periods, now with an oracle.
4. **No cost on clean data.** The estimate acts on 7% of clean periods (15% of clean steady
   ones) and changes nothing measurable (plain ÷ wide 1.00).
5. **Real ship motion is not mistaken for drifting errors at this noise.** On 73 used real AIS
   periods with 1° independent errors the estimate acted on none. (The 17 December finding that
   it reads 0.9 was on noise-free bearings.)
6. **Under all four errors (40 periods, runs cut short)** the same order holds: plain is worse
   (1.45 [1.08, 1.95]), whitening is not better (0.85 [0.70, 1.03]); the oracle invents fewer
   turns (10 against 24).

## What this does and does not say

* Not a splitter fault: the splitter is 1.17 [0.95, 1.46] times the told-truth fit under
  drifting errors, against 1.30 clean. There is no classical remedy left in the treatment of the
  errors; what would help is more information (a longer period, an ownship manoeuvre, a range
  prior), not a better error model.
* 80 periods a condition: a gain under about 20 to 30% would not be seen.
* One error family (first-order, 60 s, half the variance), the simulator's own. Real sonar
  errors are not measured anywhere in this project.
* The real-track reading covers bearings with independent 1° errors on real motion. At much
  smaller bearing noise the motion would show in the second differences.
* The turns the oracle finds beyond today's (ten of 137) are a possible small gain in the turn
  markers, not in the track; it would need the error model estimated well, and `white` (the
  estimate) finds six of them.

## Recommendation

No change to the splitter. Keep the widening. If the display should say anything, it can show
that drifting errors were detected and the bands widened (it has the estimate already).
