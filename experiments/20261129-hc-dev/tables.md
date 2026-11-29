# Spec 041: the declaration grid

Manoeuvring engagements: {'all-central': 300, 'off': 300}; held course: {'all-central': 297, 'corr-central': 297, 'off': 297, 'out-central': 297}. 13 of 168 settings within the 1.05 line. Chosen: margin 5, quiet 0.5, gate None.

## Each measure alone

| margin | quiet | gate | false, all-central | false, corr-central | false, off | false, out-central | range ÷ unhardened, all-central | range ÷ unhardened, off |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.01 | None | 0.596 | 0.293 | 0.202 | 0.215 | 1.000 | 1.000 |
| 2 | 0.01 | None | 0.455 | 0.185 | 0.054 | 0.084 | 1.003 | 1.009 |
| 3 | 0.01 | None | 0.394 | 0.088 | 0.024 | 0.064 | 1.028 | 1.011 |
| 5 | 0.01 | None | 0.310 | 0.010 | 0.010 | 0.040 | 1.011 | 1.014 |
| 8 | 0.01 | None | 0.253 | 0.000 | 0.010 | 0.030 | 1.052 | 1.054 |
| 12 | 0.01 | None | 0.202 | 0.000 | 0.007 | 0.024 | 1.091 | 1.063 |
| 20 | 0.01 | None | 0.138 | 0.000 | 0.003 | 0.017 | 1.133 | 1.117 |
| 1 | 0.01 | None | 0.596 | 0.293 | 0.202 | 0.215 | 1.000 | 1.000 |
| 1 | 0.1 | None | 0.428 | 0.135 | 0.051 | 0.084 | 1.021 | 1.008 |
| 1 | 0.3 | None | 0.394 | 0.088 | 0.037 | 0.067 | 1.037 | 1.008 |
| 1 | 0.5 | None | 0.374 | 0.084 | 0.037 | 0.067 | 1.039 | 1.008 |
| 1 | 0.01 | None | 0.596 | 0.293 | 0.202 | 0.215 | 1.000 | 1.000 |
| 1 | 0.01 | ['12', 25] | 0.145 | 0.024 | 0.017 | 0.010 | 3.010 | 6.129 |
| 1 | 0.01 | ['12', 40] | 0.088 | 0.013 | 0.017 | 0.010 | 3.130 | 6.240 |
| 1 | 0.01 | ['20', 40] | 0.131 | 0.007 | 0.000 | 0.007 | 2.633 | 5.182 |
| 1 | 0.01 | ['whole', 60] | 0.192 | 0.027 | 0.000 | 0.013 | 1.005 | 1.057 |
| 1 | 0.01 | ['whole', 115] | 0.040 | 0.000 | 0.000 | 0.007 | 1.016 | 1.090 |

## Settings within the line, lowest primary false rate first

| margin | quiet | gate | false, all-central | false, corr-central | false, off | false, out-central | range ÷ unhardened, all-central | range ÷ unhardened, off |
|---|---|---|---|---|---|---|---|---|
| 5 | 0.5 | None | 0.269 | 0.003 | 0.010 | 0.040 | 1.049 | 1.042 |
| 5 | 0.1 | None | 0.286 | 0.007 | 0.010 | 0.040 | 1.041 | 1.023 |
| 5 | 0.01 | None | 0.310 | 0.010 | 0.010 | 0.040 | 1.011 | 1.014 |
| 3 | 0.1 | None | 0.337 | 0.044 | 0.013 | 0.044 | 1.039 | 1.013 |
| 2 | 0.5 | None | 0.343 | 0.057 | 0.024 | 0.047 | 1.039 | 1.014 |
| 2 | 0.3 | None | 0.354 | 0.064 | 0.024 | 0.047 | 1.031 | 1.012 |
| 1 | 0.5 | None | 0.374 | 0.084 | 0.037 | 0.067 | 1.039 | 1.008 |
| 2 | 0.1 | None | 0.377 | 0.071 | 0.024 | 0.047 | 1.024 | 1.014 |
| 1 | 0.3 | None | 0.394 | 0.088 | 0.037 | 0.067 | 1.037 | 1.008 |
| 3 | 0.01 | None | 0.394 | 0.088 | 0.024 | 0.064 | 1.028 | 1.011 |
| 1 | 0.1 | None | 0.428 | 0.135 | 0.051 | 0.084 | 1.021 | 1.008 |
| 2 | 0.01 | None | 0.455 | 0.185 | 0.054 | 0.084 | 1.003 | 1.009 |
| 1 | 0.01 | None | 0.596 | 0.293 | 0.202 | 0.215 | 1.000 | 1.000 |

## Unhardened and chosen, with intervals

- **unhardened** [1, 0.01, None]: false declarations all-central 0.596 [0.542, 0.650]; corr-central 0.293 [0.239, 0.347]; off 0.202 [0.155, 0.246]; out-central 0.215 [0.168, 0.263]. Range, course, speed ÷ unhardened: all-central 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00), 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00), 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00); off 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00), 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00), 1.000 [1.000, 1.000] (median 1.00, twice as bad 0.00).
- **hardened** [5, 0.5, None]: false declarations all-central 0.269 [0.222, 0.323]; corr-central 0.003 [0.000, 0.010]; off 0.010 [0.000, 0.024]; out-central 0.040 [0.020, 0.064]. Range, course, speed ÷ unhardened: all-central 1.049 [0.993, 1.108] (median 1.00, twice as bad 0.06), 0.983 [0.915, 1.048] (median 1.00, twice as bad 0.05), 1.011 [0.954, 1.066] (median 1.00, twice as bad 0.04); off 1.042 [1.010, 1.080] (median 1.00, twice as bad 0.03), 1.053 [1.019, 1.089] (median 1.00, twice as bad 0.04), 1.072 [1.036, 1.117] (median 1.00, twice as bad 0.04).

## Cheaper searches against the full search

| condition | variant | declaration | range ratio | same history | s per estimate | full |
|---|---|---|---|---|---|---|
| all-central | warm | unhardened | 0.955 [0.884, 1.030] | 0.475 | 16.6 | 22.2 |
| all-central | warm | hardened | 0.978 [0.905, 1.053] | 0.535 | 16.6 | 22.2 |
| all-central | warm-broad | unhardened | 1.084 [1.004, 1.183] | 0.290 | 8.5 | 22.2 |
| all-central | warm-broad | hardened | 1.077 [0.999, 1.160] | 0.369 | 8.5 | 22.2 |
| off | warm | unhardened | 1.003 [0.919, 1.089] | 0.488 | 11.9 | 19.5 |
| off | warm | hardened | 0.990 [0.914, 1.073] | 0.518 | 11.9 | 19.5 |
| off | warm-broad | unhardened | 1.070 [0.972, 1.180] | 0.241 | 6.3 | 19.5 |
| off | warm-broad | hardened | 1.068 [0.974, 1.172] | 0.289 | 6.3 | 19.5 |
