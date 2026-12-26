# The fan display's bands, from the turn search's own tracks (spec 055)

Development work on used seed 341; nothing registered, trained or spent.

**The fault.** The fan's 90% range band held the truth on 0.56 of display times with the legs found
and 0.65 with the true legs (48 periods, bearings lost around own turns;
`../20261223-splitter-fresh/browser-port.md`).

**Two causes.** (1) The legs fit changed velocity in an instant at the middle of each turn, which
cuts the corner of a turn that lasts minutes. With the arc's displacement put back
(`fan.js`, `corner`) the median range error fell from 9.0% to 6.3% on the legs found, but the band
held only 0.58. (2) The fit took the turns and their times as known. The bands now come from 400
tracks drawn from the search's histories, each by its score and each with the spread of its own fit
(`evidence.js`, `drawTracks`).

**The softening.** Scores are divided by 3 before they become weights. At face value the first 48
periods held 0.78, softened 0.88. The value 3 is spec 013's registered temperature for candidate
histories; only 1 and 3 were tried.

**Checked on 112 other periods of the same seed** ("legs" has the corner repair; course and speed
are given the true range at the reference time):

| periods | bands | 90% range band held the truth | 50% band | half-width × ÷ | median range error | 90% course held | 90% speed held |
|---|---|---|---|---|---|---|---|
| man2, 24 | legs | 0.71 [0.58, 0.84] | 0.33 | 1.12 | 7.6% | 0.65 | 0.74 |
| man2, 24 | search | 0.96 [0.92, 0.99] | 0.55 | 1.15 | 3.4% | 0.82 | 0.87 |
| man2, 24 | search, face value | 0.84 [0.74, 0.93] | 0.48 | 1.09 | 3.5% | 0.70 | 0.74 |
| man2A, 16 | legs | 0.31 [0.14, 0.51] | 0.06 | 1.08 | 16.3% | 0.19 | 0.28 |
| man2A, 16 | search | 0.83 [0.65, 0.97] | 0.59 | 1.49 | 19.9% | 0.66 | 0.90 |
| man2A, 16 | search, face value | 0.82 [0.64, 0.97] | 0.49 | 1.52 | 19.0% | 0.56 | 0.74 |
| man2L, 48 | legs | 0.74 [0.63, 0.85] | 0.31 | 1.21 | 13.8% | 0.72 | 0.80 |
| man2L, 48 | search | 0.92 [0.85, 0.97] | 0.56 | 1.19 | 7.9% | 0.84 | 0.87 |
| man2L, 48 | search, face value | 0.89 [0.82, 0.95] | 0.41 | 1.16 | 7.7% | 0.74 | 0.76 |
| quietL, 24 | legs | 0.74 [0.58, 0.89] | 0.52 | 1.07 | 2.6% | 0.98 | 0.94 |
| quietL, 24 | search | 0.93 [0.83, 1.00] | 0.59 | 1.14 | 2.8% | 0.94 | 0.91 |
| quietL, 24 | search, face value | 0.86 [0.72, 0.96] | 0.56 | 1.10 | 2.9% | 0.89 | 0.92 |

man2: turning targets, clean. man2L, quietL: bearings lost in and after own turns, turning and
steady. man2A: wild, correlated, biased and a slow error together.

**Limits.** One simulator, whose habits the search's prior knows. Other periods, but not a fresh seed. The
course band stays narrow on turning targets (0.82 to 0.84). With messy bearings the range band holds
0.83 [0.65, 0.97] on 16 periods and the course band 0.66. The joint score and the green "best" line
still come from the legs fit, so the best line can sit off the middle of the band. With other legs
chosen the bands are the old profile and stay too narrow.

```
node scripts/research/fan_bands.mjs run <periods.json> <part.json>
node scripts/research/fan_bands.mjs read <part.json>...
```

Periods: `scripts/research/split_dev.py` (`periods`), ordinals 48 to 95 (man2L), 24 to 47 (quietL),
12 to 35 (man2) and 16 to 31 (man2A), with track, bearings, own and target states as JSON.

## The second repair: softening 12 (2026-12-23, after the second check)

The second check on fresh seed 413 (`../20261223-splitter-fresh2/`) read the 90% range band at
0.85 to 0.86 on 800 turning-target periods, not the 0.92 to 0.96 above: a hundred periods of the
seed the design grew up on flattered it. Development again; nothing registered; seeds 412 and 413
are both used.

**What was tried.** One search a period, then 18 ways of drawing the tracks: the softening of the
scores (3, 6, 12), each history's own spread scaled (1, 1.3, 1.6), and a share of tracks with a
wider spread (heavy tails). At the splitter's tuned setting (weight 0.2, margin 1).

**The rule, set before the grid was read:** on seed 412's turning targets (180 periods), among
settings whose 50% range band holds no more than 0.60, the narrowest whose 90% range, course and
speed bands all reach 0.90. That is softening 12 with nothing else changed
(`evidence.js`, `SOFTEN`). Scaling the spread instead over-fills the 50% band before it lifts the
course band: the shortfall is weight between histories, not spread within one.

**Checked on seed 413's periods, which did not choose it** (and on which the earlier figure was
already known):

**seed-412**

| periods | softening | 90% range band held the truth | 50% band | half-width × ÷ | 90% course | 90% speed |
|---|---|---|---|---|---|---|
| turning targets, 180 | 3 (before) | 0.89 [0.85, 0.92] | 0.53 | 1.14 | 0.83 [0.80, 0.87] | 0.88 [0.84, 0.91] |
| turning targets, 180 | 12 | 0.92 [0.89, 0.95] | 0.57 | 1.21 | 0.90 [0.88, 0.93] | 0.92 [0.89, 0.94] |
| steady, bearings lost, 60 | 3 (before) | 0.92 [0.85, 0.97] | 0.64 | 1.11 | 0.94 [0.89, 0.99] | 0.94 [0.88, 0.98] |
| steady, bearings lost, 60 | 12 | 0.96 [0.91, 0.99] | 0.65 | 1.15 | 0.96 [0.92, 1.00] | 0.96 [0.91, 0.99] |

Every setting on the turning targets (range, course, speed, 50% band, width):

- `s3 k1 h0x1`: 0.886, 0.835, 0.876, 0.534, 1.136
- `s3 k1.3 h0x1`: 0.918, 0.878, 0.914, 0.618, 1.166
- `s3 k1.6 h0x1`: 0.941, 0.897, 0.943, 0.680, 1.198
- `s3 k1 h0.2x2.5`: 0.908, 0.865, 0.893, 0.554, 1.155
- `s3 k1 h0.3x3`: 0.926, 0.880, 0.905, 0.565, 1.177
- `s3 k1.3 h0.2x3`: 0.933, 0.893, 0.924, 0.646, 1.192
- `s6 k1 h0x1`: 0.917, 0.873, 0.898, 0.561, 1.184
- `s6 k1.3 h0x1`: 0.936, 0.910, 0.935, 0.632, 1.211
- `s6 k1.6 h0x1`: 0.950, 0.923, 0.948, 0.666, 1.242
- `s6 k1 h0.2x2.5`: 0.927, 0.898, 0.923, 0.578, 1.207
- `s6 k1 h0.3x3`: 0.938, 0.906, 0.931, 0.581, 1.227
- `s6 k1.3 h0.2x3`: 0.944, 0.921, 0.938, 0.650, 1.238
- `s12 k1 h0x1`: 0.925, 0.905, 0.920, 0.570, 1.215
- `s12 k1.3 h0x1`: 0.940, 0.926, 0.937, 0.627, 1.249
- `s12 k1.6 h0x1`: 0.954, 0.938, 0.950, 0.678, 1.292
- `s12 k1 h0.2x2.5`: 0.939, 0.915, 0.930, 0.594, 1.241
- `s12 k1 h0.3x3`: 0.943, 0.920, 0.936, 0.606, 1.250
- `s12 k1.3 h0.2x3`: 0.951, 0.935, 0.941, 0.644, 1.283

**seed-413**

| periods | softening | 90% range band held the truth | 50% band | half-width × ÷ | 90% course | 90% speed |
|---|---|---|---|---|---|---|
| turning targets, 180 | 3 (before) | 0.85 [0.80, 0.89] | 0.49 | 1.14 | 0.82 [0.78, 0.86] | 0.78 [0.73, 0.83] |
| turning targets, 180 | 12 | 0.89 [0.86, 0.93] | 0.53 | 1.19 | 0.87 [0.83, 0.90] | 0.90 [0.86, 0.93] |
| steady, 90 | 3 (before) | 0.90 [0.85, 0.95] | 0.56 | 1.09 | 0.93 [0.88, 0.98] | 0.89 [0.83, 0.95] |
| steady, 90 | 12 | 0.91 [0.85, 0.96] | 0.60 | 1.13 | 0.95 [0.90, 0.98] | 0.91 [0.87, 0.96] |
| turning, all four errors, 40 | 3 (before) | 0.83 [0.74, 0.91] | 0.39 | 1.28 | 0.70 [0.58, 0.81] | 0.71 [0.58, 0.82] |
| turning, all four errors, 40 | 12 | 0.87 [0.79, 0.94] | 0.50 | 1.32 | 0.79 [0.70, 0.87] | 0.81 [0.71, 0.90] |
| busier targets, 30 | 3 (before) | 0.85 [0.73, 0.94] | 0.51 | 1.12 | 0.76 [0.64, 0.86] | 0.71 [0.59, 0.83] |
| busier targets, 30 | 12 | 0.92 [0.83, 0.99] | 0.57 | 1.16 | 0.83 [0.73, 0.92] | 0.82 [0.71, 0.91] |

**real**

| periods | softening | 90% range band held the truth | 50% band | half-width × ÷ | 90% course | 90% speed |
|---|---|---|---|---|---|---|
| real ship tracks, 60 | 3 (before) | 0.55 [0.47, 0.64] | 0.27 | 1.02 | 0.41 [0.35, 0.47] | 0.41 [0.34, 0.47] |
| real ship tracks, 60 | 12 | 0.72 [0.65, 0.78] | 0.35 | 1.04 | 0.56 [0.51, 0.62] | 0.63 [0.57, 0.69] |

**Reading.** On the periods that did not choose it the 90% range band holds 0.89 [0.86, 0.93] on
turning targets (0.85 before), speed 0.90 (0.78), course 0.87 (0.82); the 50% band 0.53. The price
is width: the half-width goes from × ÷ 1.14 to 1.19. Course is still a little narrow, and more so
with all four bearing errors (0.79) and busier targets (0.83, 30 periods). **On real ship tracks
the range band holds 0.72 [0.65, 0.78] and the course band 0.56**: better than 0.55 and 0.41, and
still not a probability, because the bands are ± 4% wide where the leg-and-turn model does not hold.
A softening of 12 makes histories 12 units of score apart differ by a factor of e: the score barely
ranks them, which says the evidence is overconfident rather than that 12 is a principled value.
Seed 413 was not fresh for this (its figure at 3 was known), 412 chose the setting, and no further
seed was spent.

```
python scripts/research/fan_cases.py <plan> <split> <start> <n> <work> <periods.json>
FAN_GRID=1 node scripts/research/fan_bands.mjs run <periods.json> <part.json>
python scripts/research/fan_grid_tables.py experiments/20261223-fan-bands/grid
```

Periods: seed 412 man2L 0 to 119, man2 and quietL 0 to 59; seed 413 man2L 0 to 119, man2 and quietL
0 to 59, quiet 0 to 29, man2A 0 to 39, shift 0 to 29; real: the first 60 of the second check's
real split. `grid/` holds each period's coverage under every setting.
