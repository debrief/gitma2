# A speed hint for the target and the leg splitter (development, 2026-12-26)

Owner 2026-12-26, on "the limit appears to be the information in the bearings": "can we enrich
the bearings, or add other information? What if we can suggest the speed of the contact (via
acoustic analysis tools)?" Development on used seed 413 (spec 055's second check); nothing
registered, trained or spent, no fresh seed. Scripts `scripts/research/speed_dev.py` (runs) and
`speed_read.py` (this folder's `tables.md` and `summary.json`). Run locally, every treatment
of a period in one process.

## What was done

The hint is treated as one more measurement: a Gaussian term on the log of the target's speed
at the period's start, added to the fit, the Laplace Hessian and the evidence of every history
the search judges (the hooks spec 030's carried prior used; no registered code edited). The
hint given is the true starting speed times exp(sd × g), one draw g a period shared by the
accuracy levels, stated with its sd. Treatments: bearings only; speed to 5, 10, 20 and 40%;
speed to 10% with the end ÷ start speed ratio to 2%; and a hint 30% out stated as good to 10%.

Systems: the display's splitter (search, the network's fits in the pool, weight 0.2, fewest
turns within a score of 1) and the fit told the true turns. Periods: the first 120 of "Annex
B, bearings lost in and after own turns" and the first 60 of "steady targets, bearings lost".

## Readings (bearings only ÷ with the hint, range; above 1 the hint helps)

| hint | splitter, turning targets | fit told the true turns | splitter, steady targets |
|---|---|---|---|
| speed to 5% | 1.71 [1.36, 2.14] | 1.41 [1.18, 1.69] | 1.12 [0.89, 1.42] |
| speed to 10% | 1.39 [1.13, 1.70] | 1.25 [1.08, 1.47] | 1.08 [0.89, 1.33] |
| speed to 20% | 1.22 [1.02, 1.46] | 1.13 [1.00, 1.29] | 1.10 [0.94, 1.33] |
| speed to 40% | 1.13 [1.00, 1.31] | 1.03 [0.94, 1.14] | 1.12 [0.97, 1.33] |
| 10%, and its change to 2% | 1.54 [1.25, 1.90] | 1.36 [1.15, 1.62] | 1.08 (no change to tell) |
| 30% out, stated 10% | 0.76 [0.64, 0.91] | 0.84 [0.71, 0.98] | 0.67 [0.49, 0.91] |

1. **A good speed hint adds information the bearings lack.** On turning targets the splitter's
   median range error goes from 6.2% to 3.6% with a 5% hint and 4.8% with a 10% hint; it finds
   157 and 151 of 212 turns against 141 and invents 13 and 16 against 23. The fit told the
   true turns gains too, so this is information and not a better search.
2. **It is a tail, not a shift.** The median per-period ratio is 1.27 at 5% and 1.04 at 10%:
   about a third (5%) or a quarter (10%) of periods become twice as good, about one in ten
   twice as bad, most barely move.
3. **Where it matters most is where range is weakest.** In the 11 periods with no ownship turn
   the 5% hint gives 3.5 [1.7, 7.5] and the 10% hint 2.4 [1.2, 4.4]; with an ownship turn in
   the period 1.6 and 1.3. Eleven periods: a direction, not a figure.
4. **It falls off fast with accuracy.** At 20% the gain is 1.2 and at 40% it is not separated
   from nothing. The cross-over to "worth having" sits near 10 to 20%.
5. **A confidently wrong hint hurts.** 30% out and stated as 10% costs a quarter in range on
   turning targets and a third on steady ones (median range error 1.9% to 3.3%).
6. **Steady targets with an ownship turn gain nothing in range** (already 1.9%); speed itself
   improves. One steady period in 60 was given a turn with the 5% hint (none without).
7. **Knowing how the speed changed** (the ratio, to 2%) on top of a 10% hint is worth about
   as much as halving the hint's error (1.54 against 1.39; not separated).

## Limits

* Development on a used seed, 120 and 60 periods, one draw of the hint a period, one CPU
  family. A gain under about 15% would not be seen. Not a registered result.
* The hint is the speed at one moment with a Gaussian error the system is told. A real
  blade-rate cue is speed times a turns-per-knot figure that depends on knowing the class; no
  open figure for its accuracy was found (research note 16). The "wrong hint" row is the cost
  of getting that figure wrong and not knowing it.
* Not run: clean bearings (no loss in own turns), the bearing-error conditions, busier targets,
  real AIS tracks, `ctl`, the display's JavaScript. The speed-change cue was tried only as a
  net ratio over the period, not as a time of change (which would also flag a manoeuvre).
* Other added information is not tested here: a frequency line (radial speed), which note 16
  expects to break the range ambiguity more directly, and a single range fix.

## Follow-up the same day: the owner's figure

Owner 2026-12-26: "if speed is available, it will be within 5%". Read as an optional input;
modelled as before with an sd of 5% (if "within" is a hard limit this is pessimistic). Tables in
`five/`. Still development on used seed 413 and used real periods; `--only none,s05[,s05r]`.

| condition (periods) | splitter, bearings only | with 5% speed | ratio in range | median | 2x better / 2x worse | fit told the true turns |
|---|---|---|---|---|---|---|
| turning targets, bearings lost (120) | 6.2% | 3.6% | 1.71 [1.36, 2.14] | 1.27 | 0.33 / 0.11 | 1.41 [1.18, 1.69] |
| the same, and the speed's change to 2% (120) | 6.2% | 3.0% | 2.05 [1.60, 2.60] | 1.50 | 0.40 / 0.10 | 1.55 [1.29, 1.88] |
| drifting (correlated) bearing errors (80) | 12.5% | 5.6% | 1.70 [1.30, 2.21] | 1.38 | 0.34 / 0.07 | 1.34 [1.10, 1.65] |
| all four bearing errors (80) | 12.0% | 7.8% | 1.48 [1.14, 1.89] | 1.32 | 0.35 / 0.10 | 1.67 [1.39, 2.04] |
| busier targets (80) | 8.3% | 7.6% | 1.06 [0.83, 1.35] | 1.07 | 0.26 / 0.15 | 1.13 [0.91, 1.40] |
| real ship tracks, bearings lost (57) | 1.9% | 2.1% | 1.02 [0.88, 1.19] | 1.00 | 0.11 / 0.12 | 1.02 [0.95, 1.10] |
| steady targets, bearings lost (60) | 1.9% | 2.0% | 1.12 [0.89, 1.42] | 0.96 | 0.18 / 0.12 | 1.05 [0.85, 1.29] |

1. **It holds under bearing errors**, where bearings alone are weakest: about 1.7 under drifting
   errors and 1.5 under all four. Turns found do not rise there; the gain is in the fit.
2. **Not shown on busier targets, real tracks or steady targets.** The real periods are whole
   two-hour engagements already at 1.9%; the fit told the derived turns does not move either.
3. **Who loses** (the 120 periods, post hoc): where the target changes speed during the period
   (37 periods) the single hint gives 1.14 [0.84, 1.59] with 22% twice as bad, against 2.04
   [1.55, 2.72] where it does not (83). Where the hint's draw was over 1.5 sd out (19 periods)
   0.65 [0.43, 0.96]. By the bearings-only error: lowest third 1.05, highest third 3.6.
4. **So the hint should follow the speed.** Adding the end ÷ start speed ratio (2%) lifts the
   gain to 2.05 and the median to 1.50. A hint that is a time series was not built.
5. With no hint the code path is today's (the `none` rows are the display's splitter).

Not checked on a fresh seed; the JavaScript splitter has no speed input.
