# Spec 052: confirming read on spec 049's test days (protocol, written before the run)

Step 2's rule stopped: `ctl-w-k0.25-m` cost 0.87 (median) on Annex B twins, under the 0.95
line. On real tracks of the validation days it beat `ctl`, 1.26 [1.09, 1.39]. Those 97 periods
had shaped the design twice. This read checks the real-track figure on other periods before
anyone decides whether to register. It departs from step 2's stop. The owner was asked, and the
run started while they decide.

## Data and systems

- Spec 049's test days, spent seed 383, stride 9: real targets and their Annex B twins. That is
  spec 049's own test set, scored once there for `ctl` and never for `ctl-w`. No wander twins.
- `ctl-w-k0.25` and `ctl-w-k0.25-m` beside `ctl` (the declared `ctl-d1-q0.01`). k, the model
  and the code are step 2's, unchanged.
- Plan `configs/timelate/tl-w-confirm.json`, runs file `configs/timelate/runs/w-confirm.json`.

## Reading, fixed now

- **Confirmed on real tracks** if `ctl` ÷ `ctl-w-k0.25-m` in range has a day-bootstrap
  interval wholly above 1.
- **Not confirmed** if the interval contains 1 or lies below it.
- The cost on Annex B twins is reported with its interval, as are course, speed, the thirds of
  the bound, the shares and the declarations.
- Neither outcome registers anything. Registering on the fresh pool (`real/ais-052/`, seeds
  from 384 on main) would be the owner's decision, made with the twin cost in view.
