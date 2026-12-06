# Phase 107: coherent structural witnesses and full-envelope restoration

Decision: no new alphabet. Keep Phase104 restored fixture as the comparison baseline; all historical alphabets remain rejected. This phase characterizes structural hypotheses using actual exported cubic outlines and conventional fonts, repairs two topology defects, and separates restoration working states from strict eligible commits. No policy cap is changed. No human-calibrated observer or production solver is claimed.

## 1. Actual outlines, not reconstruction alone

`outline_controls.py` flattens the authoritative exported cubic knots (anchor, outgoing, incoming) in their original physical cell coordinates and uses even-odd fill. Conventional font outlines use the verified exact DejaVu Sans Mono, Liberation Mono, and Noto Sans Mono families, fontTools' BasePen decomposition, nonzero winding fill, and the existing 29-unit line-height convention. No font files are bundled. Font fingerprints are retained in the matrices. This is a polygon approximation rather than exact cubic integration.

All 144 exported identities retain component and hole counts when curve subdivision increases from 24 to 96. Maximum polygonization symmetric difference is 0.000203 of cell area. The independent original Cairo cubic raster compared against polygon point samples has worst mean absolute difference 0.007506; antialiasing contributes to this discrepancy. The exact shape is not certified. This audit includes 4,410 unordered pairs across four rejected banks and three conventional controls. It uses the same conditional 90th-percentile convention as the earlier experimental audits; conventional fonts are evaluated leave-one-family-out. These are reference flags, not human confusion sensitivity or specificity.

## 2. Coherent branches instead of independent fragment matches

`branches.py` forms a hypothesis from three disjoint routes leaving a single medial junction. Three arclength samples per arm describe chord relationships under one common scale, orientation and arm permutation. The shortest-path tree prevents reuse of an edge by two arms. Correspondence is exact over the sampled hypotheses; length-stratified landmark choices, the Voronoi graph and bandwidth remain approximations. Structural shape score and supported shape score remain distinct. Branch length support still depends on the filtered ridge representation; thin decor can dilute that score, and observed blur/optical channels remain necessary. Missing evidence is represented as NaN/None, not zero resemblance.

At matched experimental reference-percentile thresholds, the historical open-path channel alone catches 9/15 pairings of Phase95 j/x/4/5/6/7; independent coherent branch channels raise the union to 11/15. It catches 3/3 c/d/v pairings versus 0/3 open-only. The Phase93 i/6/1 group stays 3/3; p/x/y remains 0/3 (their visual defects include awkward contour construction, not necessarily one coherent branch motif). Union counts across the 630 pairs in each bank are 213 (93), 107 (94), 156 (95), 68 (99), and 136/124/138 in held-out DejaVu/Liberation/Noto. These overlapping distributions are not adequate specificity for a production gate. The four-channel union in this paragraph uses the Phase106 open and cycle channels plus the new branch channels; corrected cycle results are recorded separately below.

Numerical stress: one synthetic branched pair under three boundary spacings, translation, 37-degree rotation, reflection and three small buffer changes. Translated scores are identical; at spacing 0.30 the rotation changes the supported score by 0.000831, reflection by 0.000651, largest tested buffer change by 0.000291. Across all spacings maximum rotation discrepancy is 0.010424. Reverse pair scores match to 1e-10. This is fixture-level stability, not a general shape-perturbation bound.

## 3. Cycle-specific ink support and topology repairs

The earlier fundamental-cycle basis misses one of two cycles in each of Noto 0 and 8. `cycles.py` extracts bounded planar ridge faces separately within each connected ink component and requires unique containment of the original polygon hole. It recovers all 85 holes across all seven banks, including the two previously missing. Connected double-loop, disconnected double-loop, nested rings and single-ring fixtures register all expected holes at spacings 0.60, 0.30 and 0.15.

During the nested-ring regression a 1.3404e-10-unit Voronoi edge was removed by the historical length cutoff without contracting its endpoints, breaking the closed graph. `native_graph.py` contracts such numerical near-zero interior edges rather than simply deleting them, and canonicalizes contour orientation and starting vertex before boundary sampling. It does not connect unrelated nearby nodes. Polygonization and rotation can still alter sample locations. Historical code remains unchanged; the new graph is used for the new branch and cycle hypotheses only. The legacy open score in the bank audit intentionally remains the original Phase106 representation.

A ring's reconstructed ink support is estimated by unioning disks along its medial cycle with radii equal to boundary clearance, intersecting the actual ink and dividing by total original glyph ink area. This distinguishes a dominant ring from a minor attached cycle and avoids using total unfiltered Voronoi ridge length as a denominator. Shape, supported-shape (one common matched cycle), and support-only statistics are independent. The support-only score does not establish matched shape. All scores are diagnostic. The original pure ring/decorated ring fixture has supported-shape score about 0.97 across the tested spacings.

| Bank | Registered holes | Eligible cycle pairs | Shape flags | Supported-shape flags | Support-only flags |
|---|---:|---:|---:|---:|---:|
| Phase94 | 18/18 | 153 | 0 | 16 | 66 |
| Phase99 | 15/15 | 105 | 0 | 3 | 36 |
| DejaVu | 14/14 | 78 | 10 | 11 | 21 |
| Liberation | 14/14 | 78 | 5 | 1 | 3 |
| Noto | 15/15 | 78 | 11 | 9 | 1 |

The shape-only channel fails because conventional font counters are themselves very similar: the pooled reference 90th percentile is approximately 0.998. The new support-only signal identifies many repeated dominant loops, but it is not sufficient evidence of identical structure. Most historical offending ring pairs remain undetected by supported shape. Do not promote this observer.

## 4. Same-witness family evidence

`family_witness.py` requires every member of a rival set to match one fixed anchor motif. It no longer permits different anchor branches or loops to supply unrelated pairwise maxima. Per-anchor witness-versus-rival arrays preserve missing observations. The maximum minimum score of the top k-1 observed rivals defines the star statistic; report mean and identity witnesses as well. This is an existential sampled common-anchor test, not an exhaustive common-cause inference or a calibrated gate. A common anchor is not proof all rivals are mutually confusable.

The Phase94 18-identity ring family has a same-anchor minimum supported-cycle similarity of 0.682; Phase99's 15-identity family has 0.640. The three controls each contain 13 loop-bearing identities, hence no 15- or 18-member star is available. This is prevalence and coherent witness evidence, not a justification for a ring quota. Phase95's specified six angular identities have a common branch minimum 0.74347; the strongest six-member conventional branch stars range from 0.779 to 0.823. That is a clear failure of the current branch model to distinguish this family adequately. No thresholds were lowered.

## 5. Full-envelope working restoration

Phase106 strict per-constraint non-regression rejects every local step even when a path through infeasible intermediate points might lead to feasibility. `restoration.py` separates an experimental minimax working trajectory from the strict commit gate. Every accepted working proposal is evaluated under all 16 rendering conditions and all 115 legacy constraints. Early rejection is permitted only when a residual exceeds the current maximum, making the working minimax objective impossible to improve. Strict eligibility still requires the unchanged independent envelope non-regression rule against the original baseline. A working step never substitutes for a qualifying checkpoint. Current directions are dense joint polls over all live geometry blocks, not a new global solver. The stored RNG and working/eligible matrices permit continuation; the new resume code checks the stored fingerprint and baseline, but the complete interrupted trajectory has not been independently regression-tested. An independent full replay of the saved result is included.

Five completed trials before bounded runs timed out; one complete proposal improves the working maximum 0.1357912225 -> 0.1355317413, but the positive squared sum rises 0.03040879 -> 0.03271939. The other three violations all regress. No strict commit. Both original and working states retain four violations. The independent evaluator replay reproduces every one of 3,680 residual values exactly (two complete 16x115 matrices). The old baseline remains the only comparison baseline, not a feasible state. No new glyph geometry generated beyond the regression fixture.

## 6. Remaining work

The major blocker is not a lack of more constraints: reliable structural discrimination remains unestablished, especially repeated angular motifs and decorated rings. The native graph is now more numerically sound but not a validated perception model. The same-witness family score establishes an inspectable nonredundant type of evidence, not defensible production caps. The strict full-envelope solver still relies on the discontinuous legacy path observer; replacing it prematurely would hide established failures. Next work: improve correspondence using common-cause motif inference with coherent attachment geometry and visibility under uncertainty, compare against held-out rejected families and controls without sacrificing independent observed/optical checks, then derive useful joint restoration directions and validate topology changes from genuinely empty programs. Full Bayesian skeletal inference is still unimplemented. No 36-identity construction qualified; no human reading superiority established. Fluency remains primary, density secondary.

## Reproduction

Run from archive root with the existing verified Phase106 environment. No new package installed. For fresh bank recomputation remove only the phase107/matrix_*.npz cache files (the audit otherwise skips existing matrices). The font binaries are system-provided and not included. All 750 previous manifest entries verify unchanged.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase107/bank_audit.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase107/audit_cycles.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase107/family_witness.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase107/test_geometry.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase107/verify_restoration.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase107/restoration.py --budget 5 --output phase107/native_reproduction
```

Restoration reproduction may take longer than the bounded experiment. The stored checkpoint can be continued with `--output phase107/native`; retain seed 106 and step 0.12. Phase107 report is not an acceptance certificate.
