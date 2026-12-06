# Phase117 — first overhaul implementation, nonqualifying

## Preservation and scope

Original local scaffold archived exactly as `original-scaffold.zip` (commit 7f8630579dadbdf7fcec553fb3565e2298a180ad; SHA256 615fa07074c903693fc3f46476e52e14a39398c1aa51395e9847621e870bc721). See `ORIGINAL_SCAFFOLD.md`. The scaffold is historical material, not an active solver or observer. Follow `phase116/ARCHITECTURE_REVIEW.md`. The protocol in `OVERHAUL_PROTOCOL.md` was committed before evaluation (6276e5afdbffbb64704a3f50ecc2a049721d3aa6). No acceptance change, no alphabet synthesized, no observer admitted.

## Retrospective human-model disagreement

All 360 anchored rival comparisons across 10 analytic reconstructed symbols, 6 model conditions, 15 model-condition pairs, and 5 empirical human kernels. Exact data sources and code in `disagreement.mjs`; results in `disagreement.json` (SHA256 bafcf4bf02543ed59ff53934c9e16645b5878900e00024bd214e11251f6ebb99); commit 7b443f437d2711add81942cbd79f0dc5aaac25bd. The audit function was executed in the connector JavaScript runtime, not a separate local Node CLI execution. Inputs pinned by Git blob identity; Phase115 human-input bytes preserved separately. Reproduce with Node by passing the exact Phase111 human-shape-evidence-v1.json, Phase112 kernet2-human.json from results/47709760447-1, and phase117/phase115-human-input.json in that order.

| Model pair | Strict reversals | First agrees with L9 | Second agrees | Human ties |
|---|---:|---:|---:|---:|
| Outer-only KerNet2 / out-of-domain raw KerNet2 | 122 | 96 | 22 | 4 |
| Outer-only KerNet2 / physical .20 | 89 | 58 | 29 | 2 |
| Outer-only KerNet2 / physical .40 | 124 | 95 | 27 | 2 |
| Outer-only KerNet2 / physical .80 | 157 | 121 | 33 | 3 |
| Outer-only KerNet2 / physical 1.60 | 171 | 137 | 32 | 2 |

On the outer/raw pair's ten strongest rank reversals the L9 kernel agrees with the outer model in 10/10 cases; on all non-tied reversals 96/118. This exposes the cost of interpreting model disagreement as interchangeable calibrated scores. These cases overlap, use only ten shapes, and the empirical data were already inspected. They are not independent human validation, actual reading errors, or evidence that the outer-only model is sufficient. It still fails nearest-rival and topology transfer. Do not optimize against either model as the sole recognition objective. All other task comparisons and cases retained. Next: a new source-disjoint empirical task or held-out set, with actual set-conditioned responses, calibration and uncertainty.

## Joint constrained numerical step

`trust_region.py`, `test_trust_region.py`, `solver-evidence.json` in commit 672faee7441b38d816b662845a63c1b337bb5346. Executed locally with Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0/HiGHS already installed; no dependency changes. Run `python phase117/test_trust_region.py` to reproduce the numerical tests. Exact source, seeded fixtures and recorded outputs retained. One primary commensurate residual family, independent guard ceilings, bounded joint linear epigraph step, exchange violated rows, evaluate every original row exactly before accepting. Acceptance requires exact primary improvement, all guards satisfied, sufficient predicted/actual gain ratio. Missing/nonfinite observations fail closed; infeasible base blocked rather than silently relaxing ceilings.

- Tied/near-active example: single-row proposal yields worst residual 1.4 from 1.0. Joint LP adds the third row and moves both coordinates by 1/30, reducing worst residual to .9666666667.
- 36-variable synthetic oracle: all 630 primary pair rows and 37 guards satisfied. Worst residual .9999409251 -> .8233517248; matches full LP. Exchange required 3 LPs, and eventually all rows. No runtime or active-set sparsity advantage established.
- Nonlinear exact guard: rejects radius .5 and .25 steps despite predicted gain; accepts .125 once exact ceiling holds. Poor local-model agreement contracts radius and retries in the test. Missing trial rows rejected; infeasible base blocked. Row ordering, positive primary scaling and deterministic replay covered by toy tests.

These are algebraic fixtures, not perceptual or geometry optimization evidence. Restoration from infeasible state, practical adaptive active-row selection, real curve/topology Jacobians, multiscale finite response initialization, uncertainty-calibrated guards, actual contextual/lexical evaluation and native geometry/export/restart certification remain open. Do not mistake local LP improvement for reading performance or a globally optimal alphabet.

## Next

Prioritize positive structural/identification evidence and independent validation; do not produce another full-count run against failed observer objectives. In parallel integrate the verified constrained step with signed-region/free-cubic feasible directions and coherent multiscale topology response proposals on geometry-only controls. All 36 identities, actual monospace advance and mapping remain joint. Preserve geometry with arbitrary curves and shapes, not fixed motifs or rejected seeds. No production gate pass; no Actions used for this step.
