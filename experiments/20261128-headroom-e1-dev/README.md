# Spec 040 E1, development: are the changes a system misses detectable?

Spent seed 321, 300 engagements per condition, 704 true changes begun by a scored row. Omission
costs from run `sl/e1-dev` (46193692676, commit a69b2ad7); C″'s segmentation and the cut
control's declared manoeuvres from run `headroom/sl-e3-dev` (46190849039). Development figures,
not results. Tables by `scripts/research/sl_e1.py`: [tables.md](tables.md) (threshold 25, plain
units), [threshold-115/](threshold-115/tables.md) (the primary condition at E2's 5% threshold),
[white/](white/tables.md) (the robust solve's whitened units).

Each change is read at the last scored row by which it had begun, on the bearings up to that row.

- Clean: 75% of changes are detectable (cost at least 25) at that row. C″ misses 36% (120 s
  tolerance); of its misses 37% [32, 43] are detectable. It misses 18% of detectable changes and
  90% of undetectable ones.
- The cut control misses 23%; of its misses 19% are detectable; it misses 6% of detectable ones.
- With the whole window, 58% of C″'s misses become detectable: part of "undetectable" is "not yet".
- Miss rate against cost is steep: 95% under 10, 75% from 10 to 25, 39% from 25 to 100, 13% over 100.
- Primary condition: C″ misses 41%; of its misses 63% are over 25 in plain units, 39% over 115
  (E2's threshold there), 45% over 25 in whitened units.
- By kind (clean, share of C″'s misses that are detectable): course 0.42, speed 0.16, both 0.52;
  0.55 where ownship's zig falls in the following leg, 0.30 where not.

**Fault in this run**: `range_at_start_m` was computed from the wrong columns (time and x), so
the range strata in `summary.json` are not usable. Fixed after the run; nothing else reads it.
C with edited bearings (segmentation from the second E3 development run, 46201767280) equals C″ on
clean data and misses 38% under the primary condition, 30% of those misses over 115.
