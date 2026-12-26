# Spec 055: decision record for the fresh-seed check (2026-12-23)

Written before seed 412 was generated anywhere. The plan is `configs/split/fresh-412.json`, never
edited from here on; `registration.json` states it in the linter's form. It is scored once, on CI.

## The question

Is the new search good enough to replace the joined-legs splitter behind the fan display, and does
the network earn its place in it?

## The rule, in order

A candidate passes if, each with its whole 95% interval (bootstrap over periods) on the good side:

- **G1, G2**: range error of the display's splitter ÷ the candidate's above 1, with bearings lost
  around own turns (250 periods) and clean (250);
- **C1, C2**: `ctl` ÷ the candidate above 0.80 on the same two splits;
- **F1**: fewer than 15% of steady targets given a turn, bearings lost (300 periods).

`search` (nothing learned) is judged first. `search+net` replaces it only if it passes as well and is
shown better: `search` ÷ `search+net` above 1 with bearings lost (**R1**) and above 0.95 clean
(**R2**). If neither passes, nothing is built.

## What these lines do and do not say

- The cost line allows up to a quarter more range error than `ctl`. It bounds a loss for a display
  that today is 5 to 7 times worse than `ctl`; passing it does not make either candidate a
  replacement for `ctl`.
- The steady-target line is a known cost against today's display, which gave no steady target a turn
  on the tuning periods. `ctl` gives one to 10%.
- The two splits are the same engagements under two bearing conditions, not two samples.
- The lines were set after reading spent seed 341 (`../20261223-splitter-dev2/`), which also chose the
  network's weight (0.1) and thresholds. The forecasts are restatements of that run (the linter's
  twelve L12 warnings); R1 is the one most likely to shrink.
- Ratios are not read by thirds of the bound: the records hold a period's median error only. The solve
  told the true turns is reported beside.

## A change from the plan, stated before the result

`configs/split/train-check.json` said a retrained network that passes its stop rule would enter this
check as a further candidate. Training was cut off at about three quarters (updates 15,065 and 14,764
of 20,000) when Modal's workspace spend limit was reached, so neither network can be judged yet. This
check runs without them. If they are finished and pass, they get a check of their own on a further
fresh seed against whatever stands here; seed 412 will not be used for that.

## Digests

```
7e368df5a52fb11554fec1af5fa7c5a86409fbcfd76a36d25a8270cfda32aa38  configs/split/fresh-412.json
c0e067cf30c51f714d674def2c7be6a1f36fa02b80b0b4c634593e3acdcc8b09  scripts/research/split_fresh.py
a6372d6ceb95ab466ae2563274491f22ede72db28621f70e83263f62f2bbe971  scripts/research/split_dev.py
da19161cac2655a429194e19de6ca9bd3152e1b58f858a49cce09bb782799624  scripts/research/split_fast.py
24bad0b7c9680b744f7816918d24081e5870ebab06ca665673f55f96ea25c288  scripts/research/split_read.py
6450ce8551d6b5326c627150c4da29f8129ed5162002a8fc3796e20b85cf8fd3  scripts/research/split_joined.mjs
```
