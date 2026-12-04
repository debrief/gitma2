# Spec 049: Annex B's manoeuvre statistics against real tracks (US-4) and a fitted prior (T012)

Development days only; no registered result. `scripts/research/real_prior_fit.py` over the
1,096 development periods (2,192 underway hours, 1,255 derived manoeuvres),
manoeuvres derived by `tma2.real.segment` at the FR-003 settings. Output: `summary.json` and the
ranges file `configs/real/real-ranges.json` (Annex B's with the target's manoeuvre keys
replaced).

| statistic | Annex B | real (development) |
|---|---|---|
| manoeuvres per 2 h | 4.8 (mean leg 1,500 s) | 1.15 (mean leg 6,288 s, censored estimate) |
| kinds course / speed / both | 0.80 / 0.10 / 0.10 | 0.67 / 0.14 / 0.19 |
| course change | 30° to 120° | 10° (derivation floor) to 115°; quartiles 20°, 34°, 61° |
| turn rate | 0.25 to 1.0 °/s | 0.16 to 0.35 °/s (5th–95th) |
| speed change | 1.0 to 3.1 m/s | 0.5 (floor) to 3.1 m/s |
| acceleration | 0.01 to 0.05 m/s² | 0.002 to 0.019 m/s² |
| time between consecutive manoeuvres | normal, mean 1,500 s, sd 546 s | quartiles 390, 785, 1,775 s |

Real targets manoeuvre about a quarter as often as Annex B's, turn more slowly and more gently,
and, when they do manoeuvre, often do so in clusters (the gap between consecutive manoeuvres is
short while the mean leg is long). Annex B's normal leg cannot express that; the fitted prior
keeps Annex B's form (a normal leg, sd set to the mean, minimum held at 300 s, shortest
observed gap 130 s) and is therefore a better-located but still mis-shaped prior.

Caveats: the turn-rate floor sits near the derivation's own threshold (0.15 °/s), so the lower
rate is partly the rule's; small turns under 10° are not counted at all; real wander that the
smoother keeps is not a manoeuvre in either table.
