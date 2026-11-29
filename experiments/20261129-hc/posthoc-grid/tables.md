# Spec 041: the declaration grid

Manoeuvring engagements: {'all-central': 500, 'off': 500}; held course: {'all-central': 297, 'corr-central': 297, 'off': 297, 'out-central': 297}. 14 of 168 settings within the 1.05 line. Chosen: margin 5, quiet 0.5, gate None.

## Each measure alone

| margin | quiet | gate | false, all-central | false, corr-central | false, off | false, out-central | range ÷ unhardened, all-central | range ÷ unhardened, off |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.01 | None | 0.620 | 0.310 | 0.172 | 0.212 | 1.000 | 1.000 |
| 2 | 0.01 | None | 0.515 | 0.168 | 0.071 | 0.128 | 1.001 | 1.003 |
| 3 | 0.01 | None | 0.455 | 0.091 | 0.034 | 0.071 | 1.010 | 1.012 |
| 5 | 0.01 | None | 0.384 | 0.024 | 0.000 | 0.024 | 1.022 | 1.037 |
| 8 | 0.01 | None | 0.286 | 0.007 | 0.000 | 0.017 | 1.052 | 1.085 |
| 12 | 0.01 | None | 0.236 | 0.003 | 0.000 | 0.007 | 1.086 | 1.112 |
| 20 | 0.01 | None | 0.168 | 0.003 | 0.000 | 0.007 | 1.135 | 1.169 |
| 1 | 0.01 | None | 0.620 | 0.310 | 0.172 | 0.212 | 1.000 | 1.000 |
| 1 | 0.1 | None | 0.465 | 0.138 | 0.067 | 0.101 | 1.015 | 0.999 |
| 1 | 0.3 | None | 0.448 | 0.094 | 0.040 | 0.071 | 1.021 | 1.002 |
| 1 | 0.5 | None | 0.438 | 0.088 | 0.040 | 0.067 | 1.023 | 1.004 |
| 1 | 0.01 | None | 0.620 | 0.310 | 0.172 | 0.212 | 1.000 | 1.000 |
| 1 | 0.01 | ['12', 25] | 0.202 | 0.067 | 0.013 | 0.027 | 3.010 | 6.680 |
| 1 | 0.01 | ['12', 40] | 0.128 | 0.051 | 0.013 | 0.027 | 3.144 | 6.858 |
| 1 | 0.01 | ['20', 40] | 0.172 | 0.007 | 0.000 | 0.010 | 2.495 | 5.430 |
| 1 | 0.01 | ['whole', 60] | 0.192 | 0.030 | 0.000 | 0.010 | 1.011 | 1.066 |
| 1 | 0.01 | ['whole', 115] | 0.027 | 0.000 | 0.000 | 0.003 | 1.031 | 1.126 |

## Settings within the line, lowest primary false rate first

| margin | quiet | gate | false, all-central | false, corr-central | false, off | false, out-central | range ÷ unhardened, all-central | range ÷ unhardened, off |
|---|---|---|---|---|---|---|---|---|
| 5 | 0.1 | None | 0.347 | 0.017 | 0.000 | 0.024 | 1.048 | 1.045 |
| 3 | 0.5 | None | 0.384 | 0.047 | 0.020 | 0.040 | 1.044 | 1.030 |
| 5 | 0.01 | None | 0.384 | 0.024 | 0.000 | 0.024 | 1.022 | 1.037 |
| 3 | 0.3 | None | 0.397 | 0.047 | 0.020 | 0.044 | 1.030 | 1.025 |
| 2 | 0.5 | None | 0.407 | 0.067 | 0.037 | 0.061 | 1.029 | 1.016 |
| 3 | 0.1 | None | 0.414 | 0.047 | 0.020 | 0.044 | 1.016 | 1.018 |
| 2 | 0.3 | None | 0.421 | 0.067 | 0.037 | 0.061 | 1.023 | 1.008 |
| 1 | 0.5 | None | 0.438 | 0.088 | 0.040 | 0.067 | 1.023 | 1.004 |
| 2 | 0.1 | None | 0.441 | 0.074 | 0.040 | 0.067 | 1.010 | 1.003 |
| 1 | 0.3 | None | 0.448 | 0.094 | 0.040 | 0.071 | 1.021 | 1.002 |
| 3 | 0.01 | None | 0.455 | 0.091 | 0.034 | 0.071 | 1.010 | 1.012 |
| 1 | 0.1 | None | 0.465 | 0.138 | 0.067 | 0.101 | 1.015 | 0.999 |
| 2 | 0.01 | None | 0.515 | 0.168 | 0.071 | 0.128 | 1.001 | 1.003 |
| 1 | 0.01 | None | 0.620 | 0.310 | 0.172 | 0.212 | 1.000 | 1.000 |

## Unhardened and chosen, with intervals

- **unhardened** [1, 0.01, None]: false declarations all-central 0.620 [0.566, 0.673]; corr-central 0.310 [0.259, 0.364]; off 0.172 [0.131, 0.219]; out-central 0.212 [0.165, 0.259]. Range, course, speed ÷ unhardened: all-central 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00), 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00), 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00); off 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00), 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00), 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00).
- **hardened** [5, 0.5, None]: false declarations all-central 0.333 [0.283, 0.387]; corr-central 0.017 [0.003, 0.034]; off 0.000 [0.000, 0.000]; out-central 0.020 [0.007, 0.037]. Range, course, speed ÷ unhardened: all-central 1.058 [1.023, 1.094] (median 1.00, twice as bad 0.05), 1.000 [0.951, 1.050] (median 1.00, twice as bad 0.06), 1.024 [0.987, 1.061] (median 1.00, twice as bad 0.04); off 1.061 [1.035, 1.094] (median 1.00, twice as bad 0.03), 1.091 [1.057, 1.128] (median 1.00, twice as bad 0.06), 1.036 [1.008, 1.063] (median 1.00, twice as bad 0.03).

## Cheaper searches against the full search

| condition | variant | declaration | range ratio | same history | s per estimate | full |
|---|---|---|---|---|---|---|
