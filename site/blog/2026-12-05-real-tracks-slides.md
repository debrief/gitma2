---
title: "Slides: the time-late control on real ship tracks"
date: 2026-12-05T13:00
tags: [slides, spec-049]
---

import Slides from "@site/src/components/Slides";

Spec 049 in one deck: real AIS ship tracks under a simulated ownship and bearings, each beside an
Annex B twin, and what `ctl` does on them. The critical account is the
[write-up](/blog/2026/12/05/real-tracks); this post is its illustrated companion.

<!-- truncate -->

<Slides slug="2026-12-05-real-tracks" />

## What the figures show

- **Track**: test engagement 0 (seed 383). The solid lines are the ownship and the real target
  from AIS. The dashed lines are the twin's ownship and the Annex B twin, which start from the
  same state.
- **Real ÷ twin by system**: the geometric mean over 395 test periods of each system's range
  error on the real track divided by its error on the twin. `ctl` and the search under each
  period's own prior are worse on the real tracks; every filter and C″ is better.
- **Where `ctl` loses**: the per-period `ctl` real ÷ twin ratio, for real periods with and without
  a derived manoeuvre. The dotted line is the registered line, 1.5.

## Reproducing the figures

```bash
git fetch origin results/timelate-r-a-test2-47440102736
uv run python scripts/research/real_charts.py --out-dir site/static/img/2026-12-05-real-tracks
```

Sidecars beside each SVG name the input digests and the commit.

## Not achieved

- The cause of R1 is not separated: slow wander, small turns and errors in the derived truth
  remain confounded.
- R1 was not read by vessel class or by range band.
- `ctl` with the fitted prior in its pool has not been scored.

## Next

The recommendation is to model slow course wander, both in the simulator and as a motion `ctl`
can fit, before fitting any further prior. This is the owner's choice.
