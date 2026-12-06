# Phase 102 — native path evidence and joint feasibility restoration

No new alphabet. Four synthetic identities only; all start from hard-empty graph variables. No earlier glyph is a construction seed. Read START_HERE.md and RUN.md; their historical commands are not new synthesis instructions. Objective and independent regressions unchanged.

## Diagnosed blur normalization defect

Phase100 observer.path_match compares normalized distance signatures and multiplies the match by the square root of the smaller fractional path length. The fraction is computed relative to total medial length of each separately blurred skeleton. observer.pair then takes the maximum over scales. Thus a small surviving fragment may receive full structural weight after blur removes other distinguishing information. This conflates stable structure with degraded appearance. The latter still matters and must be tested by the independent contextual optical gate.

`path_witness.py` anchors coverage to the original medial length, without permitting blur-induced length increases to inflate it. An exact synthetic remnant test changes a score of 1 to sqrt(.1) when a matching path is only 10% of each original skeleton, while a genuine full common path still scores 1. This is a length-based approximation, not registered tracking of the same medial branch across scales; a blur-induced new path can still score highly. It is not full Bayesian common-cause inference.

`audit_path.py` evaluated 4,410 pairs across four rejected alphabets and three conventional controls. The old score reproduced exactly in every matrix. Comparison uses each method's control-only 90th percentile (leave-one-font-out on the controls); these are diagnostic percentiles, not human confusion thresholds.

| Diagnostic | Old | Anchored |
|---|---:|---:|
| Exact-max scores across four rejected alphabets | 82 | 0 |
| Phase95 j/x/4/5/6/7 | 4/15 | 11/15 |
| Phase93 i/6/1 | 3/3 | 3/3 |
| Phase94 specified ring family | 10/105 | 0/105 |
| Phase99 0/8 | 1/1 | 1/1 |
| Phase99 t/9 | 0/1 | 0/1 |

Conventional flagged pairs: DejaVu 56 -> 69, Liberation 40 -> 56, Noto 106 -> 63. Therefore no claim of universal specificity improvement. Anchored matching is retained as a diagnostic only, not a replacement for the old gate. Ring evidence is particularly weak; need common-cause correspondence that tracks coherent features and unmatched geometry, not just length reweighting. Existing ring and angular regressions remain unchanged.

## Native joint solver

`native_solver.py`: all coordinates, widths, bend controls, tangent controls and adjacency variables are shared across a single four-identity parameter vector. Initial activation takes the three largest random latent adjacency logits per identity simultaneously. This is a small arbitrary fixture initialization choice, not a mandated glyph edge count or validated production initialization. Dense seeded Rademacher directions perturb all identities, with amplitude weighted by actual violated native pair/optical witnesses. Finite differences use the native renderer and exact Phase100 constraints, not the differentiable proxy. A minimax linear trust-region subproblem chooses a joint step; separate coupled gate flips can change topology. The implementation is a local feasibility restoration heuristic, not a general mixed-integer or global synthesis solver. No independent glyph proposal acceptance or population. All trial changes are evaluated against the native constraint vector; the anchored channel is evaluated separately, at the same experimental fixture caps, for comparison only. The original noncompensatory commit test remains mandatory. Working iterates may trade violations; they are not qualified commits.

Original 8-round experiment timed out after 3 logged rounds. The initial maximum legacy residual was .25 (reproduced in the subsequent one-round run). The flushed log records .2309036, .1920035, .1872291 at rounds 1,2,3, after 14,26,38 native evaluations. Violation counts were 11,6,8 respectively. At round 3, the anchored diagnostic maximum was .0651856 with 5 violations, not feasible. Neither full feasibility nor monotonic reduction of every residual was demonstrated. The timed-out experiment did not save the round-3 state. Subsequently added a checkpoint after every round, then reproduced round 1 exactly in a completed one-round experiment. `native_checkpoint.npz` contains the round-1 parameter vector, initial/current residuals and names. The coordinates of all four identities moved. Both the legacy and anchored strict commit checks reject the one-round state. It is an infeasible working fixture, never a seed for the production alphabet. `native_validation.json` describes the one-round completed experiment; `native.log` describes the separate incomplete three-round experiment.

Existing exact context witness regression reran successfully: 40 witnesses, maximum discrepancy 9.16e-16, nonzero gradient. Phase101 feasibility-restoration regression reran successfully. No existing gate or threshold modified. No export or human reading claims.

## Next steps

1. Improve matching with cross-scale registered branch identities and common-cause correspondence that explains both matched and significant unmatched graph/region evidence. Compare rejected families and held-out controls at equal reference flag rates; do not infer human confusion labels from these controls. Full Bayesian inference remains unimplemented.
2. Current exact finite-difference path is too expensive and retains old score pathologies. Cache native per-identity features and pair evidence; use native witness-local differentiable directions or sparse joint linearization followed by exact rescans. Complete topology/filled-region activation, geometry validation and delivered export before scaling. Do not generate a 36-glyph alphabet until a promising observer and native fixture feasibility exist.

## Reproduce

Overlay on Phase99 results plus Phase100 and Phase101 overhauls. Run from archive root with existing dependencies; no packages installed.

```
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python phase102/path_witness.py
python phase102/audit_path.py
python phase102/native_solver.py --rounds 1
python phase101/restoration.py
python phase101/witness.py
```

The `--rounds 8` experiment is expensive; checkpoints are overwritten by subsequent runs, so preserve the supplied fixture checkpoint before rerunning if needed.
