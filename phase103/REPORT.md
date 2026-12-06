# Phase 103 — registered cycles and sparse exact restoration

No new alphabet. Read Phase102 report and existing START_HERE/RUN instructions. All old acceptance thresholds and independent tests remain unchanged.

## Registered structural evidence

`registered.py` extracts a shortest medial graph cycle crossing a ray from an interior hole pixel exactly once, instead of treating an entire decorated loop silhouette or the entire graph 2-core as the ring. Across blur scales, holes are registered using overlap with their original physical coordinates (experimental IoU floor .2); ambiguous merges and new holes are excluded. Matched cycle length is anchored to original medial length. Original ring-shape correspondence and matched mass are distinct channels. This is approximate geometry, not Bayesian inference or complete branch tracking. A valid winding cycle may not be recovered on complex graphs; shortest single-ray-crossing cycles are not exhaustive. Curves use rotation/reflection invariant distance signatures, experimental kernel width .4. Pair direction is deterministic; no human calibration.

Synthetic tests: ring with attached spur retains a registered loop; solid disk does not; a broken ring cannot acquire a registered loop solely through blur. Audited 4,410 pairs across four rejected alphabets and three conventional controls. All original ring-bearing pairs in the rejected sets were observed. Comparison uses 90th percentile per channel among registered cycle pairs in conventional controls, leaving each control font out when testing it. This differs from historical all-pair/positive-only percentiles; do not directly compare those counts. Under this matched protocol, old enclosing-core and mass channel counts for Phase94 are 0 and 6 of 153; new registered weighted shape and mass are 15 and 55. For Phase99 old counts are both 0/105; new counts 5 and 21. For the held-out controls, new mass flags 15/78 DejaVu, 10/78 Liberation, 0/78 Noto vs old mass 11,15,0. Shape-only channel saturates near 1 in conventional controls and flags no rejected pairs. Ring mass improves diagnostic sensitivity but misses most pairs; no replacement gate. No quota on loops. Full registered path tracking, coherent matching of significant unmatched branches and Bayesian common-cause inference remain unimplemented.

## Native evaluation and restoration

Profile identifies duplicate extraction of latent.path_features in legacy and anchored observers. `cache.py` shares exact boolean-mask-keyed immutable path outputs within single-process evaluation scope, bounded to 256 entries. Original function restored when scope exits. Not thread-safe for overlapping evaluation scopes. Four exact evaluations (including changed and repeated states) compare 920 legacy/anchored residual values with zero error. Observed 3.322s baseline, 2.379s cached (1.396x), 80 hits and 48 misses. Machine-dependent timing, not a production-scale speedup.

`restore_native.py` uses local finite differences on each identity's native variables, then solves a single minimax trust-region LP over all directions. Local probes are measurements, never individually accepted glyphs; only full graph transactions are considered. Conflict-targeted gate flips are separate joint trials. Uses the same four-identity synthetic fixture initialization (seed 102) for controlled comparison, not a production seed. The new registered observer remains a diagnostic, not used to change the fixture policy. After 38 evaluations, worst legacy residual .1743236 (7 violations), compared with .1872291 (8 violations) in Phase102 at 38 evaluations. Initial maximum .25. Sum of squared positive residuals .1323112 -> .0566239. Anchored diagnostic maximum .1443559, worse than Phase102's .0651856 at 38 evaluations. Strict commit rejected due to cluster/whole_ink/3 and optical/2.5/center/0/1 regressions. Four-round rerun timed out after two reproducibly completed rounds; checkpoint and JSON are valid round-2 outputs. No feasible state or production optimization claim. Native geometry/export and 36-identity scaling not yet solved.

## Reproduction

Overlay this archive on Phase99 plus Phases100–102. Existing dependencies only.

```
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python phase103/registered.py
python phase103/audit_registered.py
python phase103/cache.py
python phase103/restore_native.py --rounds 2
python phase101/restoration.py
python phase101/witness.py
```

Next: cache exact per-identity/pair and contextual basis work, use active witness differentiation with exact full-context rescans, and explicitly track original medial branches across scales. Do not confuse conditional ring detection, synthetic solver feasibility, or optical stress proxies with human reading performance. The new method is insufficient to qualify a fresh alphabet.
