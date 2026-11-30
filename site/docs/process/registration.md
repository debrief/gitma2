---
title: Registering a study
description: The seed registry and the registration linter, and the faults each check exists to catch.
---

# Registering a study

Two checks run in CI before a decision record binds a plan. Both turn lessons that review panels
kept repeating into checks a tool can run.

## The seed registry

`configs/seeds.json` lists every seed from 314 onward: which spec claimed it, for which role
(tuning, validation, test, stream, noise-free, unused) and in which simulator, and any later
development reuse of a spent seed. Before this registry, "the next fresh seed" was only written
in prose in `AGENTS.md`, and parallel sessions claimed seeds 349–351 and 362–363 twice. Those
double claims are recorded with a `conflict` note.

```
uv run tma2-seeds next                                              # the next fresh seed
uv run tma2-seeds claim --spec 042 --simulator man2 tuning validation test
uv run tma2-seeds reuse 375 --spec 042 --simulator man2 --note "development"
uv run tma2-seeds check                                             # what CI runs
```

Claim a seed in a commit before anything is generated from it. `check` fails when:

- another spec claims a seed without a recorded conflict;
- the list has gaps or is out of order;
- a `"seed"` of 314 or above in `configs/**/*.json` is not registered;
- the last "next fresh seed is N" in `AGENTS.md` disagrees with `next_fresh`.

## The registration linter

Each study writes a `registration.json` next to its decision record (template:
`.specify/templates/registration.json`). The file states, in a fixed form, what the plan's prose
promises. `uv run tma2-reglint experiments/<decision>/` checks it, and CI checks every
`experiments/*/registration.json`. Errors fail the build. Answer each warning in the decision
record's README.

| Rule | Checks | Found by |
|---|---|---|
| L1 | test, validation and tuning seeds are this spec's fresh claims in the registry | specs 025–030 |
| L2 | the bootstrap unit is engagements, periods or chains, never rows | specs 025, 028 |
| L3 | a ratio reports its median per-unit ratio, shares better, twice as good and twice as bad, and the unit count; a share also reports a ratio of medians | Gate T, specs 016, 019, 038 |
| L4 | trims cut both ends | spec 019 |
| L5 | a ratio is read by thirds of the bound (warning) | spec 039 |
| L6 | a cost or non-inferiority clause passes only with the whole interval on the acceptable side; a harm clause is flagged as bounding no cost | spec 041 |
| L7 | the tuning reading and planned size are given; a line inside the planned half-width is flagged as a coin's toss | specs 015, 037 |
| L8 | each rule clause was seen to fire on tuning data | specs 017, 028 |
| L9 | chained systems exclude constructed ties | specs 026, 028 |
| L10 | every compared system is listed as scored, and the comparisons reported beside are named | Gate H, specs 037, 039, 041 |
| L11 | a soundness check gives its value under its own model and was tested against its fault | Gate T, spec 025 |
| L12 | a forecast written on the day of its source run is labelled a restatement (warning) | specs 015, 039 |
| L13 | a statistic with a threshold is reported at every registered sensitivity (warning) | specs 014, 015, 017 |

`tests/fixtures/registration/spec041-retrofit.json` shows spec 041's cost clause written in this
form. The linter refuses it (L6) and also flags the missing shares and the coin's-toss line.

The linter checks what is declared, not what is computed. It cannot see a statistic that the
scorer computes differently from the declaration. The panel still reads the code.
