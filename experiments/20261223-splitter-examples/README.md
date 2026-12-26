# Worked examples of the leg splitter (spec 055)

Four periods for the slides, each a track plot and a timeline. Development data (used seed 341,
periods not used to tune the splitter); illustrations, not a result. The result is
`../20261223-splitter-fresh/`.

The page's old splitter (joined legs) and new one (`evidence`) ran on every period below, and each
example was picked by the rule in `scripts/research/split_examples.mjs` (`RULES`), printed on its
figure. The first draft picked by the new splitter's median and 90th-percentile error; it was replaced,
after seeing which periods it gave, by the median gain and the worst loss against the old splitter.

| group | periods | true turns | old: found, invented | new: found, invented |
|---|---|---|---|---|
| man2L (bearings lost in and after own turns) | 48 | 92 | 43, 17 | 66, 8 |
| quietL (steady targets, same losses) | 24 | 0 | 0, 0 | 0, 2 |
| man2A (all four bearing errors) | 16 | 29 | 11, 23 | 13, 8 |

A turn is found when its middle is within two minutes of the true one's.

```
node scripts/research/split_examples.mjs run <periods.json> <part.json>
node scripts/research/split_examples.mjs pick experiments/20261223-splitter-examples/examples.json <part.json>...
python scripts/research/split_example_charts.py --out-dir site/static/img/2026-12-23-leg-splitter
```

Periods as in `../20261223-fan-bands/README.md`. `examples.json` keeps every third row (15 s).
