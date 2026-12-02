# A null-calibrated manoeuvre declaration against the control's margin (2026-12-01)

Development work on **spent seed 341** (spec 016's test seed), following research note 16
(`docs/research/16-time-late-literature.md`), option B chosen by the owner on 2026-12-01.
Nothing is registered, no fresh seed, nothing trained. A development run rules out large
effects, not small ones. The owner fixed the line on 2026-12-01: a false manoeuvre on at most
5% of quiet periods. Tables are generated: `tables.md` (stored paths), `fresh-tables.md`
(fresh searches), `margins.md` (the trade-off curve read at the owner's line).

## The question

Note 16 argued that one threshold cannot serve both the best track and the declared manoeuvre
list, and proposed declaring by a test whose false rate is set directly: a scan statistic
whose null distribution is simulated for each period, with the bearing sd divided out. Its
stop rule: stop if no rule lowers misses at the false rate the control reaches at margin 5.

## The rule

`scripts/research/nullscan_dev.py`. For a history on the control's elimination path, the
statistic is the largest first-order saving in cost that one more small course and speed
change would give, over candidate times, divided by the residual mean square (so the stated
sd cancels). Its null is simulated for the period (400 draws of white noise, or white plus
AR(1) with the control's estimated share and time constant, projected off the fit's
Jacobian). The rule walks the path from the fewest manoeuvres upward and declares the first
history whose statistic is under the null's 1 − α quantile. Compared with the control's own
declaration at evidence margins of 1 (the standing `ctl`) to 10 nats.

Two sets of runs. Stored paths: the histories of spec 016's test record, refitted from five
starts near the truth (a development shortcut that flatters every rule equally). Fresh
searches (`nullscan_fresh.py`): the control's pipeline from nothing, no truth, on 150 quiet
and 100 Annex B periods under each of: clean, bearing sd not told (`sigma-central`),
correlated (`corr-central`, quiet only) and all four errors (`all-central`).

## Findings

1. **The null rule's level is honest where its null is right.** Clean quiet targets: 0.060
   at the 5% level (stored paths 0.057); sd not told 0.033; correlated 0.080; all four
   errors 0.320. The simulated null knows nothing of slow bias or of outliers left after
   editing, and under the mix no level gets under 0.29.
2. **It is on the control's trade-off curve, not below it.** At the owner's 5% line
   (`margins.md`):

   | Condition | Control: margin, false rate, missed of 187 | Null rule: level, false rate, missed |
   | --- | --- | --- |
   | Clean | 2, 0.047, 59 | 0.05, 0.060, 60 |
   | Bearing sd not told | 4, 0.040, 89 | 0.1, 0.047, 83 |
   | Correlated (quiet only) | 3, 0.047, no reading | 0.02, 0.053, no reading |
   | All four errors | none reaches 5% (0.19 at margin 10) | none reaches 5% (0.29 at 0.01) |

   On stored paths (400 periods a split) margin 5 and the null rule at 0.02 are the same
   point: 66 invented and 267 missed against 68 and 263 on Annex B, 149 / 692 against
   159 / 701 on busier targets, 45 / 179 against 54 / 184 with wild bearings; under
   correlated errors the null rule is worse in range (0.908 [0.846, 0.967] of the control).
3. **One hint, not separated.** Where the sd is not told, the null rule holds its level
   without being tuned (the standing margin 1 gives 0.220 there) and at the matched false
   rate it misses 8 fewer than margin 5 (paired, period bootstrap [−17, 0]) for 2 more
   invented. Pooled over the three Annex B runs the null rule at 0.05 against margin 5 is
   21 fewer missed [−36, −6] and 14 more invented [3, 25]: a move along the curve.
4. **What does hold 5%**: the control at a margin of about 3 in place of 1, under clean,
   untold-sd and correlated errors, for 3 to 5 more misses in 187. Nothing tried holds it
   under the mix; that is spec 042's unsolved case, and this rule does not solve it.

## Verdict

By the note's stop rule, **B stops at development**: no rule lowers misses at the control's
false rate by more than the noise of 100 periods. The premise (two outputs need two
thresholds) is not refuted, but the evidence margin already is the second threshold, and a
null-calibrated statistic buys no better ordering of periods than the evidence does.

## Limits

- One spent seed; 100 Annex B periods a condition in the fresh runs, and the three
  conditions are the same periods under other errors, so the pooled figure is not three
  samples.
- Two quiet periods in the Annex B runs: the false rates come from the quiet split only.
- The stored-path refits start near the truth. The fresh runs do not, and agree.
- The statistic is first order and tests one more manoeuvre; it has little power against
  a slow change, which is also where the control misses.
- No fresh correlated Annex B run; the stored-path one stands in.
- The control's margins between 1 and 5 were read after the runs (`nullscan_margins.py`).
- This container's CPU differs from CI's: compare rules within these files only.
