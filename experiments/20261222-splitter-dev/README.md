# Leg splitters side by side (development, 2026-12-22)

Owner, 2026-12-22: research the leg splitter, "consider if we can advance it via Modal training,
or through alternate maths approaches, or optimisation techniques". The account is
`docs/research/21-leg-splitter.md`. Spent seed 341 only, 100 periods a split; nothing registered,
nothing trained, no money spent, no fresh seed.

- `tables.md`, `summary.json`: written by `scripts/research/split_read.py`.
- `presets.md`: the demonstrator's own presets, six noise draws each (`split_presets.{mjs,py}`).
  Anecdotes.

## How to run it again

Packs (generator 0.7.0; training split's SHA-256 beside each):

```
tma2-generate --seed 341 --count 1350 --ranges configs/timelate/<ranges>.json \
  --heldout-ranges configs/timelate/tl-heldout.json --format f32pack --out <work>/<split>
```

| split | ranges | `--mismatch` | SHA-256 |
|---|---|---|---|
| man2 | tl-ranges | | ab4fbf0d4c20… |
| man2A | tl-ranges | configs/gateh/conditions.json#all-central | 0305dc8fd5ba… |
| quiet | tl-quiet-ranges | | d6ca85bcade5… |
| quietA | tl-quiet-ranges | configs/gateh/conditions.json#all-central | e75041c22b89… |
| shift | tl-shift-ranges | | 460098aed761… |

`man2L` and `quietL` are `man2` and `quiet` with the bearings of ownship's turns, and of the 120 s
after each, removed (the demonstrator's default). Then, per split, `split_dev.py export`, `node
split_joined.mjs`, `split_dev.py net|control|swap|detect` in shards, and `split_read.py`. `swap` was run
on man2, man2L and quietL only; `detect` on man2 and man2L only; `starts3` was not run for the record.

## Limits

- One used seed that also served earlier development. The search weights and thresholds in the
  tables (0.1 on the network's log-likelihood, 0.1 for the veto, 0.3 for the network) were read
  here, not chosen elsewhere. A fresh seed is needed before any of this is claimed.
- `control` here is the time-late control's search from nothing with a prior-bounded start. The
  standing `ctl` also searches from C″'s answer, which these scripts leave out (it needs torch),
  so part of what the network's histories add may be what that second start already gives.
- "Range ÷ told truth" compares with a solve told the true turn times on clean and complete
  bearings of the same periods. In the lost and messy splits part of the ratio is the bearings.
- `split_fast.py` compiles the arc model's residuals (28 against 185 µs measured on a loaded machine;
  largest difference 5e-12 of a bearing sd).
- Times are for four processes on four cores of this container, Python with compiled residuals.
