# Phases 98–99: post-tail-fix joint synthesis

**Reject both alphabets.** All 36 glyphs were synthesized jointly from empty programs; no existing glyph seeds, manually designed glyphs, fixed shape bank, evolutionary population or coordinate sweeps. Fluency is primary, density secondary. No human superiority or density gain demonstrated.

## Changes and tests

98001 exercises the Phase98 raw-tail correction in the existing contextual-cut solver. The first invocation timed out after two saved rounds. Resume support was added to `phase97/cut_generate.py`; the same experiment continued from that checkpoint using a deterministic new RNG stream seeded by `[98001, 2, 98]`. This is not a bit-identical uninterrupted trajectory. Both experiments completed eight rounds, with complete original program and cubic geometry export. No old rejected alphabet was used for initialization.

99001 additionally tests `max(channel_cost) + .25 * mean(channel_cost)`, where the mean uses the fixed channel count, not just applicable channels. This gives strictly positive influence to finite nonsaturated nondominant evidence without weakening the maximum term. The solver adds an explicit worst-pair objective with weight 8 and retains a separate cap on the unaggregated maximum across the alphabet. It does not impose pairwise non-regression for every channel and pair: compensatory changes remain possible below the global caps. Missing evidence still contributes zero; this can be exploited and must not be treated as reliable evidence of difference. The coefficients are experimental modeling choices, not human-calibrated. No new dependencies. `solver_worst.py` passes the coordinated 36-way regression and ten exhaustive 3^5 subproblems. `test_aggregation.py` tests perturbations of finite nondominant channels on nine stored alphabets; all tested improvements were invisible under the maximum and visible under the experimental aggregation. A synthetic 36-way coordinated improvement is rejected by the old score and accepted by the new score. These are numerical perturbations, not human identification data.

## Results

| Metric | 97002 | 98001 | 99001 |
|---|---:|---:|---:|
| Independent exported optical minimum, sigma 2.5 | .014673 | .015349 | .013996 |
| Dominant-component errors (independent shape test) | 0 | 1 | 0 |
| Position errors (36 identities) | 30 | 21 | 24 |
| Offset-context errors (sigma 2.5, two directions, 108 each) | 56/44 | 44/52 | 55/60 |
| Enclosed counters | 8 | 17 | 15 |
| Components | 36 | 38 | 36 |
| Exact copy + blank regressions rejected | 666 | 666 | 666 |
| Glyphs with invalid/intersecting contours | 0 | 0 | 0 |
| Export topology mismatches | 0 | 0 | 0 |
| Native max-only worst cost (same corrected scale) | 1.6005 | .9925 | .9879 |
| Native max-only worst rival load | 31.7258 | 24.4661 | 22.2788 |

Both complete independent full lexical/optical and nuisance audits. Phase95's rejected optical minimum remains .02017, higher than either new result. Layout stays 15 × 29 cell units. The zero dominant-component error in 99001 partly reflects its all-connected geometry; the audit is not evidence of greater reading fluency. The 99001 native worst load is lower under a common max-only scale, but its mean .5555 remains above all three conventional controls (.4700–.4958). The aggregated cost differs in scale and must not be compared directly to max-only costs. `comparison.json` supplies both scales, including controls and rejected fixtures.

The charts reveal repeated angular filled masses, branched stroke silhouettes and a return to decorated rings. 98001 contains 17 enclosed counters, 99001 contains 15. In 98001, 31 of the 136 exported ring pairs have no native counter evidence because the descriptor sees no counter for c and 1; in 99001 all 105 pairs have finite counter evidence but only two exceed the former 10th-percentile reference risk flag. Thus avoiding extreme reference-tail similarity does not mean avoiding shared motifs. The entire counter comparison still overlooks family-level resemblance after minor counter geometry changes. This is evidence of limited observer sensitivity, not proof that the two flagged pairs are the only confusable pairs. 99001's visible hooked, forked and decorated-loop families are not acceptable. Independent offset-context errors are also extremely high. No release candidate.

## Reproduce

From root with the previously verified environment, set `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1`.

```
python phase98/test_tail.py
python phase99/solver_worst.py
python phase99/test_aggregation.py
python phase97/cut_generate.py --seed 98001 --rounds 8 --workers 4
# Actual experiment was interrupted at round 2 and resumed with:
python phase97/cut_generate.py --seed 98001 --rounds 8 --workers 4 --resume
python phase99/joint99.py --seed 99001 --rounds 8 --workers 2
python phase92/audit.py phase97/99001 --full
python phase92/regress.py phase97/99001/alphabet92.json
python phase92/components.py phase97/99001/alphabet92.json
```

The resume command is intended for a round-2 checkpoint for the actual trajectory; time-limited MILP solves can differ by machine and load. Saved programs are authoritative for reproduction of the actual geometry. Both runs save complete diagnostics. Next work should address visibility-aware shared structural evidence and exact position-uncertain recognition during synthesis; do not merely increase the number of rounds or lower thresholds. Full Bayesian common-skeleton inference is still unimplemented.
