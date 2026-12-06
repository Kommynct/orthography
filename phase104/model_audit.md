# Native linear-model failure, exact first-round trace

Reconstructed the first Phase 104 restoration round from the retained Phase 103 state, using seed 104, four directions per identity, radius 1, and finite-difference offset 0.5. No solver state or alphabet was committed. Existing policies and observers were unchanged.

## Prediction versus actual native constraints

Baseline maximum positive residual was `0.17432360751445142`; squared positive residual sum was `0.05662389074187857`.

| LP step fraction | Predicted maximum | Exact native maximum | Exact squared positive sum |
| --- | ---: | ---: | ---: |
| 1 | 0.0903049402 | 0.2150889265 | 0.0829215824 |
| 0.5 | 0.1323142738 | 0.1981495431 | 0.0678774160 |
| 0.25 | 0.1533189407 | 0.2398505336 | 0.1062536212 |

Every trial's worst constraint was `cluster/shared_path/3`. This failure is not explained solely by switching the worst family: the quarter-step trial retained the same family `[0,1,3]`.

## Concrete discontinuity

At physical blur sigma 2.5, original identity 3 had 52 thresholded raster pixels, four skeleton nodes, and a three-pixel medial path. `phase97/latent.py:path_features` discards paths shorter than `max(5, 0.20 * total_medial_length)`, so this observation supplied zero path features.

The quarter LP step changed only five threshold-mask pixels at that blur scale. Identity 3 then had six skeleton nodes and a five-pixel straight path. Crossing the hard five-pixel cutoff created two path features (the two traversal directions), each assigned surviving-path mass 1. The pair 0/3 winner consequently changed from an unblurred match with score 0.8991268 to a sigma-2.5 match with score exactly 1. Pair 1/3 similarly switched to a sigma-2.5 score of 0.9878206. The shared-path family residual rose to 0.2398505 while the secant model predicted 0.1533189. Native edge gates were unchanged; the discontinuity arose in thresholding, skeleton extraction, path eligibility, and maximum witness selection.

The full LP step also changed the worst family from `[0,1,3]` to `[0,1,2]`. Pair 0/2 then matched straight surviving paths with score 1 at sigma 2.5. Thus both witness birth and family switching matter. The original-mass diagnostic remains separate; no legacy gate was silently replaced.

Shorter steps do not make this observer response monotone. Fractions 0.125, 0.0625, and 0.03125 gave maxima 0.1802323, 0.1723219, and 0.1912357. The intermediate fraction improved the primary minimax objective but increased its secondary squared-violation sum.

## Measured proposals contain useful information

The same probes had exact improvements that the inaccurate linear combination did not retain:

| Identity | Best measured direction and side | Exact maximum | Exact squared positive sum |
| --- | --- | ---: | ---: |
| 0 | Local direction 1, positive offset | 0.1685796074 | 0.0427567253 |
| 1 | Local direction 3, negative offset | 0.1548275515 | 0.0412816501 |
| 2 | Local direction 0, positive offset | 0.1864299761 | 0.0702154027 |
| 3 | Local direction 3, negative offset | 0.2301239386 | 0.0988314966 |

No individual probe was accepted. Combining all four best block displacements produced a worse joint state (maximum 0.2193601). Combining only the two improving measured directions, then rescanning every whole-set constraint, produced maximum `0.1521086939545815` and squared positive sum `0.03456543729851656`. Half and quarter versions also improved the baseline, with maxima 0.1664388 and 0.1605063.

Joint optimization requires judging an entire proposed state against all identities, families, and contexts. It does not require every identity to move at every iteration. A fallback that reuses helpful measured directions can preserve this requirement: construct one coupled proposal, evaluate all constraints, accept only by the exact joint objective. This is neither a fixed glyph catalog nor an alphabet assembled from independently accepted shapes.

The successful two-block proposal remains infeasible under the existing fixture policy. Its role is a regression for solver progress, not a perceptual qualification or new alphabet.

## Artifacts and reproduction

`model_audit.py` reconstructs the round without writing any solver checkpoint. `model_audit.json` records all positive and negative probe measures, native witnesses, threshold-mask changes, model errors, and coupled trial results. `model_audit_states.npz` retains the exact starting parameters, measured basis, secant Jacobian, probe residual vectors, LP coefficients, step, and native rasters.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/model_audit.py
```

Journal: reconstructed exact round; compared full, half, quarter LP predictions against native constraints; traced new path birth to the five-pixel eligibility cutoff; recorded all measured probes; tested all-four and useful-two-block combinations using full joint reevaluation. No production generator or acceptance threshold changed in this audit.
