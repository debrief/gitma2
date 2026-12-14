---
title: "Slides: a model trained on real AIS tracks"
date: 2026-12-14T17:30
tags: [slides, spec-054]
---

import Slides from "@site/src/components/Slides";

Spec 054's model, trained with real AIS target tracks in its mix, beats `ctl` on real targets
on two registered tests, at a cost on Annex B targets that neither a gate nor retraining removed.
The critical account is the [write-up](/blog/2026/12/14/ais-model). This post is its illustrated
companion.

<!-- truncate -->

<Slides slug="2026-12-14-ais-model" />

## What the figures show

- **Trade**: ctl ÷ system in range on real AIS targets (x) against Annex B targets (y; range
  left, course right). One point per training seed: the large models' own tracks on the sealed
  test (seed 401), and on the re-test (seed 405) the small models' own tracks, arc read-outs and
  gates and the large models' gates. ais-smooth on the sealed test sits at the bottom.
- **Pilots**: the three retraining pilots against the small model they started from, on
  validation (seed 402), with 95% period-bootstrap intervals.

## Reproducing the figures

```bash
PYTHONPATH=src python scripts/research/ais054_charts.py --out-dir site/static/img/2026-12-14-ais-model
```

The sidecar beside each SVG names the records it reads, with their digests and the commit.

## Not achieved

- A read-out or model better than `ctl` on Annex B and real targets at once.
- A gate that is a learned judgement (it is the arc fit's acceptability).
- Track plots of single periods.
