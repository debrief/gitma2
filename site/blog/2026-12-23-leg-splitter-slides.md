---
title: "Slides: a better leg splitter behind the fan display"
date: 2026-12-23T12:00
tags: [slides, spec-055]
---

import Slides from "@site/src/components/Slides";

The demonstrator's fan display now finds the target's turns with a search over whole manoeuvre
histories, helped by an already trained network. It passed a check on fresh simulated data whose
rules were written beforehand. Turns are drawn as intervals, and marked "cannot tell" where the
bearings do not decide.

<!-- truncate -->

<Slides slug="2026-12-23-leg-splitter" />

## What the figures show

**Turns found and invented**: 250 fresh periods with bearings lost during and after each ownship
turn. The new splitter finds 374 of 492 turns and invents 38; the display's old one found 228 and
invented 127. It is level with `ctl`, the standing control.

**Four examples**: for each period, a track plot beside a timeline of ownship's course and speed, the
bearings, the target's course, and the turns that were true, found by the old splitter and found by
the new one. The periods were picked by a rule printed on each figure: the median gain, the worst
loss, a steady target given a turn, and the median with all four bearing errors. They come from
development data (used seed 341), not the fresh test.

**When to believe a turn**: the share of stated turns that were real, by how far the best history
with the turn is ahead of the best one without it. The line for "cannot tell" was read from this
same data after scoring.

## Reproducing the figures

```bash
python scripts/research/split_charts.py --out-dir site/static/img/2026-12-23-leg-splitter
python scripts/research/split_example_charts.py --out-dir site/static/img/2026-12-23-leg-splitter
```

The records are `experiments/20261223-splitter-fresh/` (`tables.md`, `turn-doubt.md`,
`browser-port.md`), `experiments/20261223-splitter-fresh2/` and
`experiments/20261223-splitter-examples/`.

## The second check (verification and tuning)

A second test on fresh seed 413, 2,222 periods, rules written beforehand
(`experiments/20261223-splitter-decision2/`, record `experiments/20261223-splitter-fresh2/`):

- The built splitter passed its five lines again. The display's old splitter ÷ it is 4.9
  [4.1, 5.8] with bearings lost, not the 8.0 of the first check; it is level with `ctl`
  (1.02 [0.95, 1.11]), not better.
- One tuning, chosen on used data, passed its rules and is now in the page: twice the weight on the
  network and the history of fewest turns within 1 of the best score. Steady targets given a turn
  fall from 8.0% to 1.8% of periods, with range error level (0.996 [0.953, 1.041]) and 15 fewer of
  754 true turns found.
- Each bearing error alone: wild bearings and an untold bearing sd do no harm, a slow bias a
  little, correlated error breaks it (and `ctl`).
- On 126 real AIS tracks (used days) it is 1.2 to 1.4 times better than the old splitter and level
  with `ctl`.

## Not achieved

- The fan's 90% bands were narrower than development said: on fresh periods the range band held
  the truth 85 to 86% of the time on turning targets (development: 92 to 96%). A second repair
  (the tracks' weight spread more evenly over the candidate histories; chosen on used seed 412,
  checked on 348 periods of seed 413) brings range to 89%, speed to 90% and course to 87%, with
  bands about a third wider. It is development work, not a fresh test.
- On real ship tracks the range band holds 63 to 72% and the course band about 55%: not
  probabilities there. Two existing real-motion models were tried
  (`experiments/20261223-fan-motion/`, development on used days). Spec 052's drift of course and
  speed, added to each drawn track at three times its fitted strength, is in the page as "Target
  motion: real ship" and reads 82% [77, 86] on 132 real periods that did not choose the setting
  (90.5% on the 120 that did). Spec 054's AIS-trained model states a better band with every
  bearing present (90% at half the width) and a worse one with bearings lost in ownship's turns
  (72%): it was never trained with gaps, and it is not in the page.
- With correlated bearing error the splitter finds half the turns, and with all four errors a
  steady target is given a turn in 28% of periods.
- It is still 1.5 to 1.6 times the error of a fit told the true turns.
- The tuned setting in the page's own code is checked on six golden periods, not at the test's
  scale. No panel review of either test record.

## Next

- From 1 January: finish the two part-trained networks and judge them by the rule written before
  launch.
