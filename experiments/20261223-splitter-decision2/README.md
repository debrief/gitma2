# Spec 055: decision record for the second check (2026-12-23)

Written before seed 413 was generated anywhere. The plan is `configs/split/fresh-413.json`, never
edited from here on; `registration.json` states it in the linter's form. It is scored once, on CI.
Seed 413 had been pencilled in for the retrained networks; they will take the next fresh seed (414).

## The questions

1. Does the first check's verdict on the built splitter (`search+net`) repeat on a second fresh seed?
2. Does a tuned scoring (network weight 0.2, and the history of fewest turns within 1 of the best
   score; `../20261223-splitter-tune/`) give steady targets fewer false turns at no material cost?
3. What the first check never looked at, reported and not decided: each bearing error alone, real
   AIS targets, and the page's own JavaScript with its bands.

## The rule, in order

`search+net` is judged first by the first check's own five lines, unchanged (each with its whole 95%
interval, bootstrap over periods, on the good side): display's old splitter ÷ it above 1 (**G1**
bearings lost, **G2** clean; 400 periods each), `ctl` ÷ it above 0.80 (**C1**, **C2**), fewer than
15% of steady targets given a turn with bearings lost (**F1**, 400 periods).

The tuned setting replaces it only if it passes the same five and also:

- **T1**: the share of steady targets given a turn (bearings lost) falls by more than 0.02: the
  paired difference, built minus tuned, wholly above 0.02;
- **T2, T3**: range error of built ÷ tuned wholly above 0.93, bearings lost and clean.

If the tuned setting does not pass, the built one stays. If the built one fails its own lines on this
seed, the record says so, the page keeps it for now and the choice goes to the owner.

## What these lines do and do not say

- T2 and T3 bound a cost at 7%; they do not ask for a gain, and none is forecast (every setting on
  the grid was level). On seed 412 (250 periods) the readings were 1.004 [0.961, 1.052] and 0.986
  [0.952, 1.017]. The line was put clear of those limits on purpose and the sample raised to 400.
- T1's line is a size worth having, not zero. On seed 412 the cut was 0.067 (29 to 9 of 300). At a
  true cut of 0.05 the rule passes about eight times in ten on 400 periods.
- The tuned setting was chosen on seeds 341 and 412, by looking at this same table. All forecasts
  are restatements of those runs.
- The tuned setting is expected to find a few turns fewer. With all four bearing errors it may cost a
  few per cent (0.956 [0.883, 1.022] on seed 412): reported, not in the rule. The page tells the
  reader that messy bearings are not handled.
- The splits with bearings lost and clean are the same engagements, as before.

## Reported beside, never part of the rule

- **Each error alone** (2% wild bearings, correlated error, a slow bias, a bearing sd not as stated;
  80 periods each on this seed): which kind breaks the splitter.
- **Real AIS targets** (spec 052's validation days, 130 two-hour periods, clean and with bearings
  lost; engagement seed 396, used once before by spec 052, so a development reading). Range, course
  and speed error are sound. Turns found and invented are not: the "true" turns are a table derived
  from smoothed tracks that misses slow and small turns.
- **The page's own code** (`evidence.js`, as a system called `page`) on every period, and how often
  the fan's 90% and 50% bands hold the truth. The bands were repaired on used data today; this is
  their first reading on a fresh seed. No band is registered: the development value (0.92) sits too
  close to any sensible edge.
- `ctl` beside everything, as before.

## Digests

```
ff41be2f10ee4c2d11e3a99794d9780a9892c04eacc824946bb959e3bf8f4bc8  configs/split/fresh-413.json
dfc4b7de2f44edfe2bd5edf9ac42bdf4e96df9a0fbdc3876f1c5916f447753c0  scripts/research/split_fresh.py
a6372d6ceb95ab466ae2563274491f22ede72db28621f70e83263f62f2bbe971  scripts/research/split_dev.py
da19161cac2655a429194e19de6ca9bd3152e1b58f858a49cce09bb782799624  scripts/research/split_fast.py
24bad0b7c9680b744f7816918d24081e5870ebab06ca665673f55f96ea25c288  scripts/research/split_read.py
6450ce8551d6b5326c627150c4da29f8129ed5162002a8fc3796e20b85cf8fd3  scripts/research/split_joined.mjs
1d3b0ede880d60fb12857f889611425e37b5da01cf2b9f6673b7231ed30900ea  scripts/research/fan_bands.mjs
2446bb754c4f5dd6140897c43e4150ca8734526f47b1822bd92356df06b37c6a  site/static/demo-data/js/evidence.js
56f46df628b1b26731c22bcb8325c20a9e24e9b8e6ba0576fb19b48345b0cc4d  site/static/demo-data/js/fan.js
01d15b0c0aace2935cef3d5d47a1719fdacd48e182fe142fe1886d0041501fce  site/static/demo-data/tlm-s1.onnx
```
