# Step 0 of the learned manoeuvre judge: the models we already have, as a cap on the control

Owner 2026-12-04: "yes - please try option 1" (a learned model that judges whether a manoeuvre
happened and leaves the track to the classical fit; under 5 dollars). Before training anything,
a free check: the manoeuvre probability of two models already trained, used to cap what the
standing control declares. Development work on **spent seed 341**: the control's stored
elimination paths from research note 16's follow-on B (`experiments/20261201-nullscan-dev/`,
150 quiet and 100 Annex B periods a condition, fresh searches, no truth). Nothing trained,
nothing searched, nothing registered. Tables: `step0.md` (`scripts/research/judge_step0.py`).

## The rule

The control declares at margin 1 as it stands. The model counts the runs of its per-token
manoeuvre probability above a threshold. The declared history is the entry of the control's
own path with at most that many manoeuvres. The cap can only remove manoeuvres; the track is
still the control's arc fit.

Models: `s1b`, spec 050's stage 1b model (weights `9e875ff7…`), and `tlm-s1`, spec 016's first
seed. Both were trained on a mix where a quarter of periods carry correlated errors or
outliers; **neither has met a slow bias or an untold bearing sd**.

## Reading

Under all four errors (`all-central`: the case spec 042 and note 16 left unsolved; 187 true
manoeuvres on the Annex B periods):

| Rule | Quiet periods given a manoeuvre | Invented | Missed | RMS log range error |
| --- | --- | --- | --- | --- |
| control, margin 1 (standing) | 0.387 | 58 | 101 | 0.438 |
| control, margin 3 | 0.267 | 53 | 109 | 0.439 |
| control, margin 10 | 0.187 | 41 | 127 | 0.499 |
| `s1b` cap at 0.3 | 0.093 | 26 | 104 | 0.429 |
| `s1b` cap at 0.5 | 0.033 | 21 | 111 | 0.440 |
| `tlm-s1` cap at 0.3 | 0.087 | 23 | 108 | 0.450 |
| `tlm-s1` cap at 0.5 | 0.020 | 17 | 118 | 0.456 |

At the misses the control has between margins 2 and 4 (105 to 114), the capped control gives a
false manoeuvre to 3 to 9% of quiet periods where the control gives 25 to 28%, and invents
about half as many manoeuvres on manoeuvring targets. No margin of the control reaches these
points; note 16's null-calibrated rule did not either (0.29 at best).

Bearing sd not told: cap at 0.3 gives 0.013 false, 15 invented, 83 missed against the control's
0.067, 18, 86 at margin 3. Correlated (quiet only): 0.013 against 0.047. Clean: the cap is on
the control's own curve (0.007, 16, 61 against 0.007, 15, 63 at margin 5), no better.

## What this does and does not show

- **It is the first learned component in the time-late track that moves the control's
  trade-off curve**, and it does so where the classical rules tried so far could not. Both
  models do it, so it is not one training run's accident.
- **Spent seed, small samples, thresholds read afterwards.** 150 quiet periods: 0.093 is 14
  periods, 0.033 is 5. The three error conditions are the same periods under other errors.
  Nothing here is a result until it is repeated on fresh periods with the threshold fixed
  first.
- **Part of the quiet-target gain is prior knowledge.** 15% of the models' training periods
  were quiet targets; the control's quiet probability is 0.01. The fall in invented manoeuvres
  on manoeuvring targets (58 to 26) is not explained by that.
- **Two detectors that must agree have fewer false alarms by construction.** The fair reading
  is along the curve, misses against false manoeuvres, as above; the track error is level
  (0.429 to 0.440 against 0.438), not better.
- The conditions lie partly inside the models' training ranges (correlated errors, outliers)
  and partly outside (bias, untold sd): which part carries the gain is not separated.
- The classical rule this might be has not been looked for (the model may be reading
  something as simple as a smoothed bearing-rate change): a control to register before any
  claim of learning.
- The control's paths here are started from nothing, without C″'s start, on this container's
  CPU: compare rules within these files only.

## Next (spec 051)

Fix the threshold and the rule, then repeat on fresh periods with fresh searches on CI (seed
392), all conditions, with the control's margins beside. A judge trained for the job (bias and
an untold sd in its mix) follows only if this holds; nothing has been spent.
