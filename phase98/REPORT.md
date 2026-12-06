# Phase 98: fix the lower-tail saturation defect

Scope: targeted correction of Phase 97's clipped similarity cost. No new alphabet was generated, and no prior geometry was reused as a synthesis seed. All prior candidates remain rejected.

The original empirical rank transform assigned all distances below the smallest reference distance m the same cost of 1. The active `phase97/combined.py` now uses `2 - d/m` for `d < m` when m is positive. This is continuous at m and strictly decreases as nonnegative raw distance increases from zero to m. The exact-copy end of this scale is 2; it is not a probability or a human-calibrated cost. The former empirical-rank transform is preserved within the reference range, except that duplicate reference knots are consolidated to obtain continuous interpolation. The existing upper tail is retained. A degenerate zero/constant reference has a finite fallback scale; missing evidence remains zero and invalid reference arrays fail explicitly. No arbitrary glyph family quotas, new dependencies or changed optical thresholds.

The maximum across channels is retained: improving a non-dominant channel alone can still leave the aggregate unchanged. This patch removes the identified lower-tail plateau, not every limitation of the observer. The choice of unit penalty increase from m to zero is a modeling decision, not measured psychophysics. The raw score and old score must not be compared as if they were on an identical scale.

## Executed regressions

- Strict numerical monotonicity over 1,000 steps from zero to the minimum and 10,000 steps over the full tested domain for each of 12 channels; boundary continuity, missing evidence, duplicate reference knots and invalid reference handling passed.
- On saved native Phase 97 matrices, all 23 previously saturated pair instances acquire distinct costs within each alphabet (3, 10, 10). All 23 register an improvement when their below-minimum raw channel distances are moved halfway to the respective reference minima. These are synthetic distance perturbations, not rendered new glyphs.
- 97003's `3/5` pair has corrected cost 1.904786; `b/f` has 1.006460. Previously both cost 1. Their simulated halfway tail improvements yield 1.452393 and 1.003230 respectively.
- All 1,890 pooled conventional-control pairs retain their old costs to floating point tolerance (maximum error 1.12e-16); flag counts unchanged (217/230/205). This is not independent human validation.
- Real compact MILP solver: in a synthetic 36-identity problem where mixed rewrites worsen similarity and all 36 joint changes improve raw distances without escaping the clipped region, the old observer accepts zero changes and the new observer accepts all 36, at zero MIP gap. Existing 36-way regression and ten exhaustive small solver problems also pass.
- Imported active generation and contextual-cut modules and verified they resolve to the patched observer. New runs save the risk version in their metadata. Existing optical and lexical audit code untouched; full geometry audits not rerun because geometry did not change.

## Reproduction

Extract this patch over the root of `phase97_results.zip`. The original Phase 97 archive remains immutable; the patch replaces five Python modules and adds this report and regression. From extracted root:

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase98/test_tail.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase97/solver_compact.py
```

Next fresh synthesis, when requested:

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase97/cut_generate.py --seed 98001 --rounds 12 --workers 4
```

The next generation still needs exported-geometry inspection, independent structural and contextual recognition tests. This patch alone cannot establish a promising alphabet or fully learned human reading superiority.
