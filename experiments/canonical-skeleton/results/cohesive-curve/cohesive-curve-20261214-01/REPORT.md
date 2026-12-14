# Phase217 — pre-construction execution failure

[Run 49393913899](https://github.com/Kommynct/orthography/actions/runs/49393913899) · [tests](tests.log) · [constructor error](constructor.log) · [failure](failure.json).

All 31 regressions passed, but the CLI failed before constructing the latent charts. The curve-path dataclass shadowed `pathlib.Path`, so creating the output directory raised a TypeError. No MILP was solved, no group was materialized, and no structural or physical results exist. This is not a negative result about the algorithm.

Repair: rename the internal class to `CurvePath`; add an entrypoint regression that exercises actual chart allocation and no-incumbent archive creation with an explicitly mocked solver. Preserve the exact construction protocol, physical limits, witness schedule, thresholds and budgets. A fresh explicit request following the user's instruction to continue executes the first real Phase217 construction. It is not an automatic retry or a new search of rejected geometry. Keep this failed archive immutable.
