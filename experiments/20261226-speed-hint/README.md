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
