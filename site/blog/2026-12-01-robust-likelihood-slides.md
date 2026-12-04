---
title: "Slides: the time-late control under bearing errors, and a learned proposer"
date: 2026-12-01
tags: [slides, spec-045]
---

import Slides from "@site/src/components/Slides";

Spec 045 put three bearing-error models inside `ctl`'s search (a whitened correlated error, a
Huber density and a slow bias), each tuned on its own declaration first. By the plan's rule
none goes forward: `ctl`'s wild-bearing editing and widened sd already take what they offer,
and the bias model harms. Beside it, spec 016's trained model as a start of the search gave no
accuracy, only speed, and the owner held the GPU spend. `ctl` stands unchanged.
[Kickoff](./2026-12-01-robust-likelihood-kickoff.md).

<!-- truncate -->

<Slides slug="2026-12-01-robust-likelihood" />

## What the figures show

**ctl ÷ variant in range** (spent seed 341, 48 periods a split, each variant at its own
declaration fixed on seed 340): whitening is level everywhere (0.943 [0.704, 1.222] on
correlated errors, where alone it differs from `ctl`); Huber 1.159 [0.964, 1.423] with 2%
outliers and 0.861 [0.730, 1.008] on clean Annex B data; the bias model 0.558 [0.402, 0.757] on
held course. The rule asks for a pooled mismatch gain of 1.05 with no harm on Annex B or held
course; only whitening passes the harm screen, at 0.998.

**The learned proposer** (same seed, periods 96 to 143): adding the model's start to `ctl`'s two
starts finds more evidence in 2 to 5 periods of 48 and no more accuracy (0.957 [0.914, 0.991] on
Annex B); the model's start alone is level and 2 to 5 times faster, but a weaker start under the
busier manoeuvre statistics (13 of 48 periods short of `ctl`'s evidence).

## Critical reading

- Whitening switches on at the same correlated share as `ctl`'s widening, so outside the
  correlated split the two are the same system; the null there is no surprise.
- Huber and editing do the same job; with editing in front, Huber has little left to do, and
  without it (`huber-raw`) it is no different.
- The bias explanation (confounded with range) is a reading; the stored bias estimates can test
  it.
- 48 periods a split and one seed: differences under about 15% are not separable at this size.

## Reproducing the figures

```bash
uv run python scripts/research/tlr_rescore.py <results branch record> experiments/20261201-tl12r-tune/summary.json experiments/20261201-tl12r-dev
uv run python scripts/research/tlr_tables.py experiments/20261201-tl12r-dev
uv run python scripts/research/tlp_tables.py experiments/20261201-tlp-dev
uv run python scripts/research/tl12r_charts.py --out-dir site/static/img/2026-12-01-robust-likelihood
```

## Not achieved

- No registered comparison on fresh seeds; 378 and 379 are claimed and unused.
- No GPU training (owner's choice after the proposer check).

## Next

- Step (c) of the owner's programme: an uncertainty that can be shown.
