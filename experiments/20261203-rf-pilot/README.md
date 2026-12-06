# Spec 050 pilot: the refining model on a T4 with four cores

Actions run 47193875117 (plan `configs/regress/rf-pilot.json`, commit a2a4c77), results branch
`results/gputrain-rf-pilot-47193875117`. Fifteen minutes; the weights are not carried.

- 986 updates of 256 periods in 900 s: 280 periods a second (spec 016's single-pass model of
  eight layers: 453). The GPU is the limit (the generator gives about 2,900 a second on four
  cores), and the figure is what 6 + 3 × 3 layer passes against 8 predict.
- Mixed precision with four unrolled passes was stable.
- Validation (512 periods of the stream's own seed, a monitor only), median |ln range error|
  at updates 250, 500, 750: last pass 0.322, 0.247, 0.163 (held course 0.320, 0.225, 0.123);
  first pass 0.368, 0.311, 0.280.

Sizing that follows: each stage 1 arm runs 14,000 updates (3.6 million periods, about 3.6 h for
the geometry arm) under a 13,800 s limit; at the ledger's 0.78 dollars an hour the two limits
and the pilot come to about 6.2 dollars at most. This is under a third of the periods spec
016's models saw, so its 0.62 is a looser reference still; the twin is the control.
