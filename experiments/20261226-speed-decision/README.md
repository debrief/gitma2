# Spec 055: decision record for the fourth check, a speed input (2026-12-26)

Written before seed 417 was generated anywhere. The plan is `configs/speed/fresh-417.json`, never
edited from here on; `registration.json` states it in the linter's form (0 errors; its forecasts
are restatements of today's development run and are labelled so). Scored once, on CI
(`speed/fresh-417`, workflow `speed.yml`). Nothing trained, nothing spent. Seed 416 stays
reserved for the retrained splitter networks' check (another thread).

## The question

Owner 2026-12-26: "what if we can suggest the speed of the contact (via acoustic analysis
tools)?", then "if speed is available, it will be within 5%". Development on used seed 413
(`../20261226-speed-hint/`) read a gain in range of 1.71 [1.36, 2.14] on turning targets with
bearings lost, 2.05 when the speed's change over the period is also told, 1.5 to 1.7 under
bearing errors, and nothing on steady targets. Does that hold on a fresh seed?

## Systems

The display's splitter as it stands (search, the network's fits in the pool, weight 0.2, fewest
turns within a score of 1), in Python (`scripts/research/speed_dev.py`), under three treatments
of the same periods in one process:

- **bearings only** (today);
- **speed to 5%**: the target's speed at the period's start times exp(0.05 g), g a standard
  normal draw per period from its own stream, stated with an sd of 5% in log;
- **speed to 5% and its change to 2%**: the same and the end ÷ start speed ratio.

Beside: the fit told the true turns under each treatment.

## The rules

Each on the paired per-period ratio of median range error, bearings only ÷ with the input, 95%
interval by bootstrap over periods:

- **S1**: speed to 5%, Annex B with bearings lost (400 periods planned): wholly above 1.00.
- **S2**: speed and its change, the same split: wholly above 1.00.
- **S3**: speed to 5% under all four bearing errors (200): wholly above 1.00.
- **N1**: speed to 5% on steady targets with bearings lost (200): wholly above 0.90 (no harm).

**The speed input holds if S1 and N1 hold.** S2 and S3 are reported with their own verdicts.
Development spreads (sd of the log ratio 0.9 to 1.4) make each line decidable at these sizes.

Reported beside, deciding nothing: drifting errors alone; medians and the shares better, twice
as good and twice as bad; course and speed; turns found and invented; steady targets given a
turn; periods where the target changes speed against those where it does not.

## Limits known beforehand

The hint's error is Gaussian and the system is told its size; a hint wrong beyond its stated
accuracy is not in this check (development: 30% out stated as 10% costs a quarter). One
simulator; real tracks showed no gain in development and are not re-run. The page's JavaScript
has no speed input: a pass licenses building one, which is the owner's choice.
