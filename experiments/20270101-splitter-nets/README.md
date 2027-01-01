# Spec 055: the retrained splitter networks, read by the rule written before launch

Development data (spent seed 341, the periods research note 21 read); nothing registered, no
fresh seed. The two fine-tunes of spec 016's network (`configs/regress/split-s1.json`,
`split-s2.json`; stopped three quarters done by Modal's spend limit on 2026-12-23, resumed and
finished on 2027-01-01) are read by `configs/split/train-check.json`, written before they were
launched: at one threshold for both, each seed must reach F1 0.79 on Annex B periods with
bearings lost and give at most 0.05 of steady periods a turn.

- Weights: `results/gputrain-split-s1-51269351991` (`d211f7cb…`), `results/gputrain-split-s2-51269519519`
  (`3b9cfbbb…`), 20,000 updates each.
- Plan `configs/split/dev-341-nets.json`, CI run 53123873363 (`results/splitter-dev-341-nets-53123873363`),
  read by `scripts/research/split_fresh.py read` (`tables.md`, `summary.json`) and
  `scripts/research/split_check.py` (`check.json`).

## Outcome: the rule fails, by one seed and 0.008

| network alone, threshold 0.3 | F1, bearings lost | steady periods given a turn |
|---|---|---|
| untouched network, gaps filled (control) | 0.742 | 0.20 |
| split-s1, lost bearings as lost | 0.782 | 0.04 |
| split-s2, lost bearings as lost | 0.800 | 0.04 |

split-s2 meets both lines at 0.3; split-s1 meets them at no threshold (0.782, 0.781, 0.780 at 0.3,
0.2, 0.4). The rule asks for each seed, so by `if_failed` the retrained networks are not used and
no fresh-seed check is run for them (seed 416 stays unused).

## Beside the rule

As detectors on their own the retrained networks are better than the untouched one: the same
share of turns found with a fifth of the false turns on steady targets. Inside the display's
splitter (evidence search plus the network, tuned setting) that buys nothing: untouched ÷
retrained in range is 0.97 [0.92, 1.02] and 0.97 [0.91, 1.04] with bearings lost, 0.97 and 0.99
clean, 1.05 [0.99, 1.13] and 1.04 on busier targets, median 1.00 everywhere, turns found 132,
130, 129 of 187. The search's own evidence already decides what the network proposes; this
agrees with the third check (the search's starts are not the limit). The threshold was chosen
on the periods it is read on, which favours the networks; they still fail.

Spend: both resumes ran about 45 minutes on a T4 each; with December's part the two seeds cost
about $4.80 of the $8 approved (the ledger undercounts interrupted runs).
