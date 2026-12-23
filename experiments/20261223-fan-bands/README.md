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
