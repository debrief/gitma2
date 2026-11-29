# Spec 041, check on a second spent seed (374)

The setting the rule chose on seed 321 (margin 5, quiet probability 0.5, no gate), run through
the standard scorer on spent seed 374: `headroom/hc-check-man` (46250842596, 300 manoeuvring
engagements, clean and `all-central`) and `headroom/hc-check-held` (46250835220, 149 held-course
engagements, four conditions), commit 1cb33daa. Development figures, not results. Nothing was
re-tuned on this seed.

**Held course** ([held.md](held.md)): share of engagements with a false manoeuvre.

| | C″ | C, edited | cut control | hardened | hardened, warm start |
|---|---|---|---|---|---|
| clean | 0.007 | 0.007 | 0.148 | 0.020 | 0.013 |
| outliers | 0.805 | 0.040 | 0.221 | 0.027 | 0.034 |
| correlated | 0.826 | 0.826 | 0.329 | 0.027 | 0.013 |
| primary | 0.940 | 0.846 | 0.597 | 0.295 [0.221, 0.376] | 0.315 |

Hardened − unhardened under the primary condition, paired: −0.302 [−0.376, −0.228].

**Manoeuvring** ([man/tables.md](man/tables.md)): range against the told-truth solve.

| | clean | primary |
|---|---|---|
| cut control ÷ T0 | 1.251 [1.117, 1.392] | 1.425 [1.277, 1.595] |
| hardened ÷ T0 | 1.316 [1.171, 1.468] | 1.458 [1.299, 1.627] |
| C″-robust ÷ T0 | 1.649 | 1.887 |
| **hardened ÷ cut control** | 1.052 [1.009, 1.096] | 1.023 [0.976, 1.072] |
| C″-robust ÷ hardened | 1.272 [1.141, 1.421] | 1.289 [1.139, 1.461] |
| hardened warm ÷ hardened | 1.005 [0.930, 1.080] | 1.077 [1.013, 1.145] |

- The accuracy cost repeats: 5.2% clean (4.2% on seed 321), 2.3% primary (4.9%). On clean data
  the point is on the 5% line; the interval is not wholly above it.
- The warm start, chained on the hardened declaration as the quoted run will chain it, costs
  7.7% [1.3, 14.5] under the primary condition. Development had it level, but there it was
  chained on the unhardened declaration. It is kept as a secondary system, not the registered one.

**Matching, one to one** ([match.md](match.md); costs from spec 040's seed-374 records):

| | C″ | cut control | hardened |
|---|---|---|---|
| clean: detectable changes missed | 0.191 | 0.080 | 0.090 |
| clean: undetectable changes missed | 0.866 | 0.716 | 0.825 |
| clean: declared spans matched to no change, a row | 0.47 | 0.19 | 0.15 |
| primary: detectable changes missed | 0.254 | 0.105 | 0.122 |
| primary: declared spans matched to no change, a row | 2.12 | 0.52 | 0.38 |
| chance of "finding" a change (clean; primary) | 0.33; 0.49 | 0.30; 0.31 | 0.29; 0.29 |

The hardening gives up mostly undetectable changes (72% → 83% missed on clean data) and few
detectable ones (8% → 9%). The chance rate is high for every system: about three in ten true
changes are "found" by another engagement's declarations at ±120 s, and half under the primary
condition for C″. Miss rates are therefore flattered for all, and most for C″ under errors.

The trade rule tried on this seed (`rules.json`, by `scripts/research/hc_rules.py`): hardened
preferred. A rehearsal on spent data, not a result.
