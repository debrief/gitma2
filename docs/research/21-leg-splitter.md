# 21. Can the leg splitter be improved?

22 December 2026. Owner: "Invest some effort in researching the leg splitter, consider if we can
advance it via Modal training, or through alternate maths approaches, or optimisation techniques."
Development readings on used seed 341 (`experiments/20261222-splitter-dev/`); nothing registered,
trained or spent.

## Answer

**Yes, by a better search, and without new training.** The demonstrator's splitter (joined legs) is
well behind what the project already has. The time-late control's evidence search, started also
from the turns that the already-trained network suggests, finds about half as many turns again,
invents fewer, and cuts the median range error from 12% to 4% (28% to 6% with bearings lost around
ownship's turns, the demonstrator's default).

**Modal is not the next step for the splitter.** On simulated targets the combination already finds
94% of the turns that leave a mark in the bearings. Most of the rest cannot be seen by any method.

| 100 simulated periods, 187 true turns | found | invented | median range error |
|---|---|---|---|
| **Complete bearings**: joined legs (display today) | 90 | 40 | 12.2% |
| evidence search | 133 | 20 | 4.1% |
| evidence search + network | 135 | 13 | 3.7% |
| told the true turns | 187 | 0 | 2.8% |
| **Bearings lost around own turns**: joined legs | 83 | 44 | 28.1% |
| evidence search | 120 | 27 | 7.8% |
| evidence search + network | 134 | 11 | 5.6% |
| **All four bearing errors**: joined legs | 69 | 146 | 75.3% |
| evidence search | 85 | 61 | 14.4% |
| evidence search + network | 100 | 57 | 12.7% |

A turn counts as found when its middle is within 120 s of a true one. "+ network" is the row
"same, plus 0.1 x network log-likelihood" in `tables.md`: the network's turns are extra starting
histories, and its probabilities add a small weight to the evidence. That weight was read on these
same periods.

## Why the display's splitter falls short

It fits straight legs with an instant change of velocity at each knot. Each knot adds two free
velocity terms with no knowledge of plausible speeds or turn rates, a fixed penalty and at most
four knots. Three consequences:

- It finds 82 of 107 strong turns, and 8 of 26 moderate ones (evidence search 103 and 21).
- Its answer is a moment, so 80% of the time the target is really turning falls inside a leg that
  it calls steady (evidence search 44%). Showing each turn as two minutes either side would bring
  that to 44% and give up 10% of the steady time. This is a likely contributor to the fan
  display's true velocity falling outside its region. That link was not tested.
- Unmodelled errors become turns: with all four bearing errors it gives 63% of steady targets a
  false turn.

It is the best of the three in one respect: on steady targets with clean noise it invented nothing,
where the evidence search gave 10% of them a turn (3% at a stricter margin; 1% if a turn must also
have a network probability of 0.1).

## The three routes

### Optimisation: worth doing

- **The search does get stuck.** Adding the network's histories found one with clearly more
  evidence in 10 to 18 of 100 manoeuvring periods, and range error there fell 2.3 to 3.3 times. Over
  all periods the gain is 1.14 [1.02, 1.33] on complete bearings and 1.29 [1.11, 1.54] with bearings
  lost. The median period does not change.
- **A purely classical wider search** (take one turn out and put one in, or add two at once) gets
  part of it: 1.10 [0.99, 1.25] and 1.11 [1.00, 1.28], at three to four times the run time.
- **Starts bounded by the prior** are needed. An unbounded one-leg start ran away to 10¹¹ m in one
  period and spoiled the whole search.
- **Compiling the residuals** made them about six times faster and changed nothing else. The
  search takes a median 2 to 3 s, and up to about 40 s (78 s on busier targets).

### Alternate maths: little left on simulated data

- **Detectability is the limit.** Leaving out each true turn and refitting shows how strongly the
  bearings require it. Of 187 turns, 54 add less than 25 to the fit's χ², and no method finds more
  than 16 of those. Of the other 133 the evidence search finds 124 and the combination 126 (113 and
  125 with bearings lost). This measure takes turns one at a time, so it is a guide, not a bound.
- Exact change-point programmes [1] are too slow at 1,440 rows with a nonlinear bearing model.
  Reversible-jump sampling [2] needs hundreds of thousands of steps and mixes poorly. Neither
  addresses the limit above. Credible sets for change times [3] would suit the display ("turned
  between 14:02 and 14:07"), but the published method covers shifts in mean and variance, not
  changes of slope. The candidate histories the search already keeps could give such an interval.
- Theory agrees: in Gaussian noise a network can at best tie a likelihood-ratio test, and wins
  only where the noise model is wrong [4].

### Modal training: no case yet

- **Where bearings are lost**, the network looked like a clear case for retraining: it never saw
  such gaps, and gave 30% of steady targets a false turn. Filling each gap with a smooth curve
  before the network reads it costs nothing, and recovers most of the loss on manoeuvring targets
  (F1 0.64 to 0.74, against 0.79 with complete bearings). Steady targets still get a false turn in
  20%. In the combination the evidence then removes most of what remains: F1 0.81 with bearings
  lost, the same as with complete ones.
- **Under all four bearing errors** the network alone places turns better than the search (F1 0.62
  against 0.51), so learning does have something to offer there. But spec 051 already trained for
  this ($3.43) and showed no gain over the untrained-for-purpose model.
- **On the demonstrator's presets** the network is poor: 7 of 18 turns found and 17 invented on the
  two turning presets, 12 invented on "good geometry". These have three ownship turns and close range,
  which its training did not cover (a likely cause, not tested). Retraining could fix this; the
  search already does (15 of 18 found, 8 invented).
- **If money is spent**, a fine-tune with lost bearings, three or more ownship turns and messy
  errors is about $2 a seed on a T4 by spec 016's measured rate (4 million periods at 453 a second,
  about 2.5 h at $0.66). Two seeds with a margin: a cap of $8. Kill test: stop unless the network
  alone reaches F1 0.79 with bearings lost and false turns on at most 5% of steady targets. The
  expected prize is a splitter that answers in 0.1 s, not a more accurate one.
- Learning's one clear win in this project is on **real ship tracks** (spec 054: 1.5 times better in
  range than the control). No splitter was tested on them here. That is the better use of Modal.

## Critical review

- One used seed, 100 periods a split. The combination's settings were read on the same periods,
  so its margin over the evidence search is optimistic. The margin over the display's splitter is
  far larger than that.
- **This disagrees with an earlier result.** The proposer check of 1 December
  (`experiments/20261201-tlp-dev/`, 48 periods) found no accuracy gain from the same network as a
  start. There the control also started from C″'s answer; here it starts from nothing. Some of the
  gain may be what that start already provides. A fresh-seed comparison must include it.
- The gain is a tail: about one manoeuvring period in seven improves a lot, the rest not at all.
- Picking the best evidence without a margin gives 7 to 8% of steady targets a false turn on clean
  noise and 33% under all four errors. The messy case is not solved by anything tried here.
- On the presets the evidence search invented turns where the bearings say little: 6 in six draws of
  "endfire", 4 in six of "no-zig". The network veto removed all of them, but cost 3 of the 15 turns
  found on the turning presets. A display must be able to say "cannot tell".
- All targets are simulated and turn as the prior assumes. On busier targets the search finds 142
  of 299 and the combination 159.
- The search is Python. The page needs a port, and up to a minute of waiting must be hidden or cut.

## Recommendation

1. Confirm the combination on one fresh seed, against the standing control with its C″ start, with
   a declaration margin and the steady-target false rate in the rule. CI only, no cost.
2. Then put it behind the fan display: gaps filled for the network, evidence search, turns shown as
   intervals, "cannot tell" where candidates disagree.
3. Hold Modal for real ship motion, not the splitter.

## Sources

1. Exact continuous piecewise-linear fitting by mixed-integer programming: <https://arxiv.org/pdf/2602.11947>
2. Velocity-jump reversible-jump sampling: <https://arxiv.org/html/2509.21226v1>
3. MICH, credible sets for change points: <https://arxiv.org/html/2507.01558v2>
4. Li, Fearnhead and others, change-point detection by neural networks, JRSS B 2024: <https://academic.oup.com/jrsssb/article/86/2/273/7517020>

Not read: the bearings-only papers from Toulon on HAL (the site refused automated access).
