# Phase 105: registered original path support

## What was wrong

Legacy extraction discarded paths shorter than five raster pixels or 20% of the surviving medial graph. Once a blurred fragment crossed that cutoff, its mass was normalized by the surviving graph. A tiny fragment could therefore go from unobserved to mass 1. Phase 104 reproduced this inside the native solver: a three-pixel fragment became a five-pixel path after five threshold-mask pixels changed, producing an exact shared-path score of 1 and reversing the predicted joint improvement.

Phase 102 multiplied that score by the ratio between current and original total medial length. That fixed one denominator problem but did not establish correspondence. A blurred path formed by merging previously disconnected components could still inherit “original” support. In the independent Phase 105 counterexample, eight isolated disk skeletons have zero original medial-edge length; blur creates a long new path, and the old total-length ratio clips to 1.

## Implemented replacement

`registered_paths.py` keeps physical coordinates and original edge identities throughout observation.

1. Extract original and blurred ink components and medial graphs in the same physical frame. Exact positive region overlap supplies component lineage. Merged, split-ambiguous, and newly born components cannot claim one-to-one original path provenance.
2. For one-to-one components, assign current medial nodes injectively to original nodes. Unmatched dummy assignments are allowed. A candidate match is geometrically eligible only inside the original node's local stroke-support disk, whose radius comes from the original ink distance transform. No new tuned distance cutoff substitutes for the removed five-pixel threshold.
3. Map each observed edge to an original graph route. That route must remain supported near the observed edge: every original route node's stroke-support disk must intersect it. This prevents a new short bridge across a C-shaped counter from claiming the long original route around the C. Reusing one original edge for multiple observed edges is marked ambiguous.
4. Enumerate every connected node-pair shortest path. There is no five-pixel or surviving-mass eligibility cutoff. A retained witness must contain only registered edges, form a coherent simple original-node walk, and count unique source edges once. Unsupported portions are never used in a retained full-path signature; contiguous supported paths remain separate candidates.
5. Weight each retained witness by `min(matched original length, supported current length) / original total medial length`. Original length remains fixed across blur. Observed-but-unregistered paths retain a separate observed-evidence channel.

Geometric signatures resample the actual medial polyline; the previous one-pixel polygon simplification is removed. This matters when comparing old and new numerical values: the change includes both correspondence and short-path representation, not a denominator adjustment alone. The existing intrinsic-distance kernel width remains 0.055. No acceptance policy or prior source module was edited.

Exact dominance pruning keeps the largest-support witness for an identical signature. Pair search skips only candidates whose mass bound cannot exceed the current maximum; it does not impose a candidate cap. Full alternative path records remain available for provenance inspection. Independent brute-force checks verify that pruning preserves scores.

## API and missing evidence

`describe(raster)` returns original coordinates, edges, total physical length, and per-scale graphs, component lineage, node assignments, original routes, failure reasons, path records, and states. Explicit states distinguish retained fragments, born paths, unregistered observations, lost path observations, and absent paths.

`pair(left, right)` returns separate `retained` and `observed` entries. Each contains `score`, `available`, and an auditable witness. Unavailable scores are `None`, not zero dissimilarity. Witnesses contain current and original coordinates in physical cell units, component IDs, path lengths, unique source-edge IDs, and the matching kernel. The input convention remains two raster samples per physical unit.

## Causal validation

The Phase 104 three-pixel and five-pixel fragments are now both observed. Their maximum original-support fractions are 0.1359246 and 0.2740831, instead of an absent observation suddenly becoming mass 1. The full registered pair 0/3 score changes from 0.8968302 to 0.9013876. Those numbers are diagnostics, not calibrated confusion probabilities or proof of acceptable distinction.

Independent adversarial fixtures cover parallel-component merges, a collinear new bridge, isolated disks forming a new path, C-shaped closure, within-component branch collapse, a stable bar, a stable bend, and a solid disk. The initial independent review checked 31,912 retained paths for source-edge conservation, coherent source walks, geometric support, and exclusion of unsupported geometry. Born disk paths correctly have unavailable retained evidence while preserving observed collision evidence. Follow-up brute-force parity checked 28 retained/observed comparisons, including saved rejected glyphs and reversed pair order.

## Retained-bank characterization

All seven banks completed: four rejected alphabets and three verified exact conventional font families, 630 unordered pairs each, 4,410 total. These data characterize the new channels. They do **not** validate human confusion sensitivity, false-positive rates, or acceptability of any alphabet; no such ground-truth labels are supplied by this audit.

| Bank | Legacy median | Retained median | Observed median | Exact score 1, legacy / retained / observed |
| --- | ---: | ---: | ---: | ---: |
| Phase 93 | 0.795213 | 0.750373 | 0.805606 | 7 / 0 / 1 |
| Phase 94 | 0.740823 | 0.688467 | 0.803370 | 15 / 0 / 21 |
| Phase 95 | 0.754932 | 0.691505 | 0.821556 | 15 / 0 / 10 |
| Phase 99 | 0.862109 | 0.676243 | 0.896120 | 45 / 0 / 10 |
| DejaVu Sans Mono | 0.689017 | 0.679149 | 0.698751 | 0 / 0 / 3 |
| Liberation Mono | 0.694215 | 0.672818 | 0.701728 | 0 / 0 / 1 |
| Noto Sans Mono | 0.713147 | 0.673121 | 0.709208 | 0 / 0 / 0 |

Literal exact-one totals are 82 legacy, 0 retained, and 46 observed. The absence of retained saturation follows from the changed support and path representation; it is not evidence that previously rejected glyphs became acceptable. Both channels have available evidence for all 4,410 pairs after taking the maximum across scales. That does not mean every scale was observable: at sigma 2.5, retained-pair availability is 78/630 for Phase 93, 378/630 for Phase 94, 406/630 for Phase 95, 496/630 for Phase 99, 3/630 for DejaVu, 1/630 for Liberation, and 0/630 for Noto. Full per-scale missingness and five-number distributions are retained in the JSON.

Measured aggregate bank runtime was 482.164 seconds: 145.455 seconds for descriptor extraction and 336.709 seconds for pair matching. DejaVu and Liberation each took approximately 123 seconds; their larger path frontiers dominate matching cost. The DejaVu bank contained 231,163 endpoint-pair path hypotheses across all views, reduced by exact identical-signature dominance to 133,176 retained and 186,820 observed frontier entries. Maximum single-view frontiers were 3,704 retained and 3,898 observed. Peak memory was not instrumented. These machine-dependent timings are prototype measurements, not production-scale performance claims.

## Remaining limitations

The correspondence procedure is a conservative geometric hypothesis, not a fitted causal or perceptual model. Component-overlap classification, stroke-support disks, injective assignment, and shortest-route choices can reject valid correspondences. The hard invariants are auditable uniqueness and length conservation; an assignment optimum is not proof of perceptual identity. Shortest-path enumeration is exhaustive over endpoint pairs, not over all possible non-shortest paths.

The source graph still comes from a thresholded raster skeleton. Fixed native geometry can therefore yield different original graphs under changed numerical coverage integration or sampling phase. In the retained nine-render stress test, corrected pair-score ranges are approximately 0.098, 0.136, 0.128, 0.128, 0.102, and 0.193. For pair 1/3, integration sample counts 4, 8, and 16 give scores 0.831059, 0.917459, and 0.816485; every winner is at zero blur. Remaining instability is already present in the original binary skeleton and signature, independently of blur registration. No smoothness or numerical convergence claim follows from the provenance fix.

Original-fraction evidence is also insufficient as a standalone similarity criterion. The independent dilution fixture adds thin peripheral lines to a thick bar. Original medial length rises from 27.707 to 204.707 physical units while all three blurred masks remain exactly equal to the plain bar. The registered fraction falls to about 0.379616; observed evidence remains 1. Whole-shape and full-gray optical channels must remain independent, noncompensatory checks. Lower registered support cannot establish that two glyphs are distinguishable.

No new alphabet was generated or qualified. Native geometry, numerical sampling, coherent whole-family correspondence, and human reading validation remain separate requirements.

## Reproduction and journal

Use the verified existing NumPy 2.3.5, SciPy 1.17.0, and scikit-image 0.26.0 environment; retained-bank rendering additionally uses the existing Pillow/Cairo/fontTools stack and verifies exact conventional font families. No new dependency was added.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/path_registration_review.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/audit_registered_paths.py
```

`registered_paths_validation.json` and `registered_paths_matrices.npz` contain completed bank audits, the Phase 104 causal witness, and fixed-geometry sampling stress. Resume the bank audit with `--resume`; it verifies the observer source digest before reusing completed results.

Journal: verified installed graph/assignment APIs; replaced total-length-only anchoring with explicit source routes; added unmatched states and original-stroke support checks following independent merge/shortcut counterexamples; removed short-path eligibility cutoff and polygon simplification; independently checked conservation and exact pruning; profiled one full retained bank before broader audits; retained sampling and dilution failures as limitations instead of relabeling them successful separation.
