# Spec 055: decision record for the third check, three search starts (2026-12-25)

Written before seed 415 was generated anywhere. The plan is `configs/split/fresh-415.json`, never
edited from here on; `registration.json` states it in the linter's form (0 errors; its forecasts
are restatements of today's development run and are labelled so). Scored once, on CI
(`splitter/fresh-415`). Started on the coordinator's go-ahead under the owner's "progress without
M/L training"; the display is not changed until the owner has seen the result.

Seed 415 had been pencilled in for the retrained splitter networks; they take the next fresh
seed (416).

## The question

The display's splitter starts its evidence search from the single best one-leg fit under each
prior. Development on used data (`../20261225-type-motion/`, "A wider search for every target")
read a small gain from starting at the best three instead (`split_dev.search(..., "starts3")`):
on 60 used periods of seed 413, standing ÷ three starts 1.036 [0.999, 1.104] with bearings lost
and 1.066 [0.976, 1.173] clean, every median per-period ratio 1.00, no steady target given a turn
by either, at about three times the search time. Does that hold on a fresh seed?

## Systems

- **standing**: `search+net, tuned` (one start; the network's fits in the pool, weight 0.2, the
  history of fewest turns within 1 of the best score), as built after the second check.
- **candidate**: `three starts`: the three-start search's histories with the same network fits
  and the same scoring. This is the form that would be built.
- beside: `one and three starts` (both searches' histories pooled, what the development run read).

`ctl` and the page's own JavaScript are not run; the first two checks decided those.

## The rule

Both are first judged by the standing lines (each with its whole 95% interval, bootstrap over
periods, on the good side): display's old splitter ÷ system above 1 with bearings lost (**G1**)
and clean (**G2**), 600 periods each; under 15% of steady targets given a turn with bearings lost
(**F1**, 400 periods). Three starts replaces the standing setting only if also:

- **W1**: standing ÷ three starts in range error wholly above 1.00, Annex B with bearings lost
  (600 periods). This is the deciding split because the display loses bearings in ownship's
  turns by default.
- **W2**: the same ratio on clean Annex B wholly above 0.97 (a cost line; the two splits are the
  same engagements).
- **W3**: the share of steady targets given a turn, three starts minus standing, wholly below
  +0.02 (400 periods, bearings lost).

Otherwise the standing setting stays.

## What the lines do and do not say

- W1 asks only that a gain exists. Its size is the thing to read: a few per cent as a tail (the
  typical period unchanged) for three times the search time is a judgement for the owner even if
  W1 holds, and the record will say so. On 600 periods the interval's half-width is about 0.017;
  W1 holds about nine times in ten if 1.036 is the true size and one time in three at half of it.
  The development figure was read after looking at nine groups, so it flatters.
- W2 and W3 put the burden on the candidate: a cost above 3% or 2 points of false turns must be
  ruled out, not merely not shown.
- The development run's real-target readings (fishing 1.12, major warships 1.09, others level)
  are not in the rule: real periods here are used days and are reported only.
- Not tested: more than three starts, the swap moves, or the page's own JavaScript with three
  starts (it would be ported only if this passes and the owner wants it).

## Digests

```
14547d23b7a0e8eb3ef0cbb020415c9ba9e976d55e384d14b90c1dc270bd395c  configs/split/fresh-415.json
6bf8a0f802b2250a4043e9623a39fd3bbbcc730c5199b333ce52bacc34565ec1  scripts/research/split_fresh.py
a6372d6ceb95ab466ae2563274491f22ede72db28621f70e83263f62f2bbe971  scripts/research/split_dev.py
da19161cac2655a429194e19de6ca9bd3152e1b58f858a49cce09bb782799624  scripts/research/split_fast.py
24bad0b7c9680b744f7816918d24081e5870ebab06ca665673f55f96ea25c288  scripts/research/split_read.py
6450ce8551d6b5326c627150c4da29f8129ed5162002a8fc3796e20b85cf8fd3  scripts/research/split_joined.mjs
01d15b0c0aace2935cef3d5d47a1719fdacd48e182fe142fe1886d0041501fce  site/static/demo-data/tlm-s1.onnx
```
