# Research: a following gate and a last look

## R1. What the row already knows about its errors

`headroom.hard.cut_path` (spec 041, unchanged) stores per estimate: the split scan's maximum
over the whole history on edited bearings, the number of bearings edited out, and the estimated
correlated share (spec 016's second-difference estimate at lags to 60 s). Looked at on spent
seed 375, held course (rows):

| condition | correlated share, median | rows with an edited bearing | scan, 95th percentile |
|---|---|---|---|
| clean | 0.04 | few | 11 |
| outliers | 0.00 | nearly all | 12 |
| correlated | 0.60 | 0% | 53 |
| primary | 0.56 | nearly all | 89 |

On manoeuvring engagements the scan's median is about 1,400 and 4 to 8% of scored rows are under
25, 15 to 16% under 115. So a gate at 115 blocks about one manoeuvring row in six and one at 15
one in twenty to fifty.

**Decision**: the gate reads these three stored quantities and nothing else. No new search is
needed to evaluate any setting: every declaration is read from stored paths.

## R2. Normalising the statistic was tried first and set aside

On seed 375 (exploration, scratch): dividing the scan by the squared effective-sd ratio makes
the correlated-only null equal to the clean one (95th percentile 53 to 12) and leaves the primary
one at 77. Projecting out a bearing offset and drift (one to three polynomial columns) removes
power faster than null (rows missed at the worst-condition threshold: 13 to 14% with none, 28 to 58%
with them). Dividing by the scan's own median over candidate times flattens every null and
removes all power (98% of manoeuvring rows under the threshold). ~~What is left under the primary
condition is the slow bias.~~ **Withdrawn after review**: that sentence was never tested. What
is left is mostly the untold sd (both mixes draw the true sd up to 1.5 times the stated one);
see `experiments/20261129-gc-dev/review.md`.

**Decision**: two threshold levels chosen by flags, not a normalised statistic. The normalised
gate also cost more under the primary condition (1.14 to 1.24 at thresholds 40 to 115) than the
plain one (1.03 at 115), because the estimate of the share is noisy.

**Consequence, stated before any run**: the flags cannot see a slow bias. A gate that works under
the primary condition may be keying on its outliers. (Missed here: the flags cannot see an untold
sd either, and that turned out to be the larger part.) Conditions `bias-central` and `cbs-central`
(the primary mix without outliers) are in the study for that reason.

## R3. The last look

The declaration (`timelate.hedge.declared`) walks the elimination path while the next step costs
less than the margin. A history with two manoeuvres whose first removal costs more than the
margin stops the walk even where "no manoeuvre" is nearly as good. On seed 375, post hoc: a last
look at margin 5 alone gives 0.37 false under the primary condition for 1.011 clean and 1.027
primary; spec 041's margin 5 without it gives 0.38 for 1.037 and 1.022.

**Decision**: the last look is a separate margin against the path's last history, applied after
the walk; the walk keeps the cut control's margin 1 and quiet probability 0.01, so the quiet
probability of 0.5 (knowledge of the evaluation's design, spec 041's panel) is not used.

## R4. The grid and the selection rule

Grid (`configs/gc/protocol.json`): last-look margin none, 3, 5, 8; no gate, or a one-level gate
at 15, 25, 60, 90 or 115, or a two-level gate with the low level 15 or 25, the high level 60, 90
or 115 and flags: edits ≥ 1, edits ≥ 2, share ≥ 0.2, share ≥ 0.4, or a pair of an edits flag
with a share flag. 216 settings.

Selection, on seeds 321 and 375 pooled: among settings whose range cost (gated ÷ cut control,
geometric mean over engagements) is at most 1.03 on every manoeuvring condition measured, the
lowest value of the larger of the two held-course false rates under the primary condition and
under `cbs-central`; ties by the lower worst cost. Taking the larger of the two mixes keeps a
setting that keys on outliers alone from being chosen for the primary condition's sake. The
cost line for selection (3%) is inside the decision line (5%) so that the choice is not made at
the edge of the line (spec 041's panel).

**What was already seen when this was written**: the grid on clean and primary data of both
seeds (exploration, scratch scripts). Not yet seen: manoeuvring data under outliers only,
correlated only and bias only; held course under bias only; anything under `cbs-central`. The
selection is therefore not blind; the fresh seed is what decides.

## R5. Pairing

Spec 041 ran `cut-ctl` and `cut-hard` as separate jobs, so each paired figure compared two
searches (noise, and 0.320 against 0.333 for the same setting). Here every control is read from
one stored search per estimate (`tma2-hcut`), on CI.

## R6. Beside

The solve told the true manoeuvre times, C″-robust, C with edited bearings and the regressors
come from a `headroom.yml` plan on the same seed (clean and primary), with the three cut
controls run there too through `tma2-hpredict --cut`. Those cut controls are separate searches;
they are read only against the systems in their own run. Decided figures come from the paths.

## R7. Sample size

Spec 041's paired false-rate difference had a half-width of 0.05 on 297 engagements; the range
ratio's half-width was 0.03 on 500. With 300 manoeuvring engagements a condition the half-width
is about 0.035, so a true cost of 1.5% bounds below 1.05 and one of 3% probably does not.
Manoeuvring: 500 engagements for clean and primary (the decided pair), 300 for the other four.

## R8. The second step (after review): the size of the errors

The mixes draw the true bearing sd log-uniformly between 1/1.5 and 1.5 times the stated one.
Spec 016's estimate of the correlated share fits second-difference variances in units of the
stated variance with no free scale, so a larger true sd is read as "no correlation".

**Decision**: `follow.error_state` measures two levels directly from the edited bearings: the
second-difference variance at lags of 8 to 12 rows (about the total variance, `scale`) and its
ratio to the level at lags of 1 and 2 rows (`rise`). A joint fit of scale, share and correlation
time was specified first and dropped before any setting was evaluated: on synthetic errors the
three trade off. Grid and rules: `configs/gc/protocol-2.json`, committed before evaluation. The
decision rule now requires the gain under both mixes.

**Named beforehand**: slow bias alone will not be fixed; long lags pick up the bearing's own
curvature, so the scale reads high on fast geometry and will flag some clean rows.

**Not in this step**: giving the estimated sd to the search itself. The gate reads stored
searches; a search that used the estimated sd would need new searches for every setting.
