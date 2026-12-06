# Phase 108: coherent whole-glyph and enclosing-loop correspondence

Decision: no new alphabet. No historical fixture is eligible. Keep the Phase104 restored state as the independent comparison baseline. Phase108's new four-identity working checkpoint is a useful but ineligible restoration state. It must not seed a production alphabet. No historical acceptance threshold changed.

## 1. What failed in Phase107

Independent local subpath scores discard attachment relationships. A high cycle-shape score says nothing about whether the same enclosing structure explains most of the ink or whether the remainder is a conspicuous distinguishing feature. Pairwise maxima also need not share one common region across a family. Conventional `b/d/p/q` reuse geometry under reflections and rotations; treating those transformations as evidence of structural repetition is intentional, but a structural resemblance measure is not a human reading-confusion classifier. The three conventional fonts are reference comparators, not labeled negative examples.

## 2. Whole-outline registration

`coherent.py` canonicalizes each valid polygon by centroid and rotation-invariant convex-hull diameter. A sampled 64 x 64 field proposes transforms using FFT correlation; 16 sampled orientations, both reflections, three relative scales (0.8, 1.0, 1.25), and translations on the proposal grid are searched in both directions. Three proposals in each direction are scored by polygon-area Dice overlap; the strongest is refined in both coordinate frames by a bounded three-level coordinate poll. The result is an approximate transform search, not a certified global optimum. Coordinate polling here fits correspondence only; it does not synthesize or independently freeze glyph identities.

Every measurement thereafter uses the SAME transform. Native polygon intersection reports ink overlap and unmatched original area separately for each member at radii 0, 0.025, 0.05 and 0.10 times the geometric-mean aligned diameter. Buffered polygon intersections approximate tolerance to minor shape differences; these are not psychophysical thresholds. Boundary length outside the counterpart's tolerance region supplies independent geometric evidence of long thin protrusions that contribute little area. Exact zero-radius boundary containment is numerically ill-conditioned, so the raw value is retained but excluded from the boundary-tolerance summary. One-to-one component and hole assignment uses overlap under this same transform, not independent part alignment; both-absent hole evidence is unknown (NaN in arrays, null in JSON), while one-absent is actual mismatch. For single-component glyph pairs, component overlap duplicates whole Dice; it must not count as an independent vote.

Reused Phase107's authoritative exported cubic-outline polygonization and verified conventional families. The original curves are approximated by polygons, not exact analytic Bezier intersection. All 4,410 unordered pairs (630 per bank) were evaluated. `whole_*.npz` preserves transforms, both original-area residuals and boundary residuals at all tolerances, one-to-one assignment evidence and source metadata. Reference flags use the same experimental conditional 90th percentile as earlier audits, leaving out the evaluated font for conventional controls. No thresholds were fitted to the rejected identities.

| Bank | Whole Dice flags / 630 | Whole tolerant-area flags / 630 | Ring pairs flagged by whole tolerant area |
|---|---:|---:|---:|
| Phase93 | 18 | 37 | 0/1 |
| Phase94 | 39 | 108 | 35/153 |
| Phase95 | 114 | 158 | 12/21 |
| Phase99 | 239 | 348 | 55/105 |
| DejaVu Sans Mono | 77 | 65 | 35/78 |
| Liberation Mono | 61 | 67 | 36/78 |
| Noto Sans Mono | 56 | 54 | 23/78 |

Phase95's specified `j/x/4/5/6/7` family triggers 10/15 Dice and 7/15 tolerant-area flags; `c/d/v` triggers 3/3 Dice. Phase93's `i/6/1` family triggers only 1/3 Dice and tolerant-area flags, whereas the earlier path observer detects all three. Phase94 `g/m/1/4` triggers none of the five whole-outline channels. These are substantial remaining blind spots. Phase99's previously problematic `0/8` and `t/9` both trigger tolerant-area flags. Phase107's cycle-supported channel flagged 3/105 Phase99 ring pairs; whole-outline tolerant area flags 55/105. These different channels are complementary, not a direct replacement or a measured confusion-rate improvement.

## 3. One shared spatial template for a family

`whole_audit.py` intersects every aligned rival in the SAME anchor coordinate frame. Exact family support is common ink area divided by the largest aligned member's original area (minimum member coverage). Tolerant support starts from a common region inside the anchor and all rivals' tolerance buffers, then measures the minimum coverage of that same region's support across original members. Both anchor and minimum-member coverage are retained. A small anchor cannot inflate minimum coverage just by being a subset of all other forms. Two different pairwise matches cannot be combined into an imaginary shared template. Synthetic fixtures demonstrate zero common support for two disjoint pairwise witnesses, and 0.5 minimum support where a tiny anchor alone would score 1.

The search over arbitrary groups is heuristic: each anchor uses the top k-1 whole tolerant-area rivals at sizes 3, 4, 6, 10, 15, 18; it does not exhaust all subsets or jointly optimize family alignments. The Phase95 six-glyph group has common exact support 0.4361 and tolerant support 0.7579. The strongest tested conventional six-member stars have exact support 0.6540--0.6705 and tolerant support 0.8284--0.8602. Thus even coherent whole registration is not sufficiently selective under the arbitrary reference-percentile convention. For all 18 Phase94 rings exact minimum shared support is just 0.0325, tolerant 0.3690; for all 15 Phase99 rings it is 0.0921 and 0.5154. This also exposes a new problem: a transform chosen to maximize complete ink overlap can be displaced by attachments away from the common ring.

## 4. Cycle-anchored whole-glyph correspondence

`loop_alignment.py` obtains planar medial faces from actual native polygon holes, requiring unique full containment of an original hole. It samples each enclosing loop at 32 arclength landmarks. All sampled cyclic shifts, path directions, and reflection choices are searched using least-squares similarity fitting; six strongest fits in each direction propose whole-glyph transforms. The transform maps the entire glyph, not just the ring. Approximate union of original loop medial disks defines its reconstructed ink support. All other ink is the complement. At the chosen transform, record loop-shape fit error, exact shared ring ink, tolerant shared ring ink relative to total original glyph ink, unmatched attachments and whole-outline Dice, without counting attachment differences as ring similarity. Tolerance is 0.1 of the geometric mean aligned loop radius, experimental. This is a deterministic common-template hypothesis; it is not full Bayesian common-cause inference.

All 85 counters recovered across seven banks, yielding all 514 eligible ring pairs. No missing-loop pair treated as separation. Exact ink partition error across stored witnesses is recorded in `correspondence_tests.json`. Ring registration explains ink dominance but still fails to identify most of the visually repetitive loops when shape agreement is required:

| Bank | Ring pairs | Loop exact flags | Loop tolerant flags | Loop support-only flags |
|---|---:|---:|---:|---:|
| Phase94 | 153 | 2 | 9 | 66 |
| Phase99 | 105 | 2 | 6 | 36 |
| DejaVu | 78 | 10 | 11 | 21 |
| Liberation | 78 | 5 | 1 | 3 |
| Noto | 78 | 6 | 10 | 1 |

Support-only flags show repeated dominant enclosing structure but do not establish matched shape. Do not make a ring quota or treat all closed paths as interchangeable. The current model still lacks a robust motif-agnostic description of shared topology with continuous geometry and perceptually meaningful unmatched attachments. It also lacks a simultaneous common latent-template fit for all family members. The new cycle alignment is diagnostic, not a new veto or reward.

## 5. Constraint-directed full-envelope restoration

Phase107 random dense polling barely moved the full-envelope objective. `scenario_solver.py` chooses critical rendering conditions from the worst current violations and obtains positive/negative coupled secants with nonzero live-variable movement in every identity block. A linear program minimizes the largest predicted residual over all active conditions, then minimizes positive residual sum at that optimum, using a convex mixture of measured secants without extrapolation. The synthetic mixture test requires two directions jointly to improve minimax; the LP finds weights 0.5/0.5 and maximum 0.1 versus 0.2. Every accepted working proposal still requires the complete 16 x 115 residual matrix. New violating conditions can be added to the active set after a full-check rejection. Model predictions and sampled conditions never authorize acceptance. Working states and strict eligible states remain separate. The unchanged baseline non-regression gate governs eligibility.

First round (seed 108, four paired directions, radius 0.28): 18 subset condition evaluations and 16 full conditions. The solver selected one measured dense secant (the actual trial did NOT combine multiple secants), moving each of the four blocks by 0.14. Its active-condition predicted maximum was 0.0831815, but the full check gave 0.1111111 due to other rendering conditions. This confirms the necessity of the full envelope. It improved the Phase107 working maximum 0.1355317 to 0.1111111 and removed the pair/shared_path/1/3 violation. Original Phase104 baseline maximum is 0.1357912 with four violating constraints. Three remain in the Phase108 working state: cluster/whole_ink/3 (0.0320077), pair/shared_path/1/2 (0.1111111), and cluster/shared_path/3 (0.1047629). The pair/shared_path/1/2 residual exceeds its original 0.1027961, so strict commit fails. No new eligible checkpoint.

A separate two-round invocation reproduced every saved first-round array exactly, then timed out before completing the next transaction. The first-round checkpoint remains retained; no claim of complete second-round evaluation or restart-resume support. Independent uncached replay of the original baseline and retained working state reproduced all 3,680 residuals exactly. Scenario search remains a four-identity fixed-topology regression, not the required unrestricted 36-identity synthesis. Historical evaluator and acceptance policy remain unchanged.

## 6. Verification and next work

`test_correspondence.py` verifies transform inversion, transformed copies, reversed pair scoring on tested fixtures, small vs long attachments, same-template family support, missingness, one-to-one regions, and all 514 stored loop mass partitions. Four transformed-copy Dice values exceed 0.9957, but this is fixture-level evidence, not a global invariance certificate. Small-attachment boundary similarity is 0.9895; long-thin-attachment similarity falls to 0.8633, with ring support remaining above 0.926. All 799 historical SHA256SUMS_PHASE107 entries verified unchanged. The new alignment search, tolerance radii, sample counts and restoration settings are experimental decisions, not human-calibrated parameters. No human testing, new alphabet, or proof of reading superiority.

Next: a motif-agnostic mass-attributed medial graph with coherent graph/attachment edit evidence, distinguishing geometric repetition (invariant transformations allowed) from optical identification risk (physical position and orientation). Inference must penalize both meaningful shared structure and distinguishing information lost under viewing uncertainty; no inapplicable-channel reward, no arbitrary family quotas, and no conventional-font percentile interpreted as human ground truth. For solver work, improve active-case exchange with checkpointed probe results and structure-aware directions, preserving complete-condition strict eligibility. Production requires all 36 identities jointly constructed from empty geometry, with unconstrained geometry, no historical seeds or finite-bank selection. Fully learned English reading fluency remains primary, actual density secondary.

## Reproduction (from archive root)

Use the existing archive environment and verified exact conventional font families. No bundled font files. Python 3 with installed numpy 2.3.5, scipy 1.17.0, shapely 2.1.2, fontTools and the earlier requirements. Limit BLAS/OMP threads to one when running worker pools. Existing outputs are retained; whole/loop evaluation skips banks whose output matrices exist. To recompute into this directory, remove only the corresponding generated matrices and rerun; retain the shipped original results separately. Historical files must not be overwritten.

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase108/whole_audit.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase108/whole_audit.py report
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase108/audit_loops.py
python phase108/audit_loops.py report
python phase108/test_correspondence.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase108/scenario_solver.py --rounds 1 --directions 4 --radius .28 --output phase108/native_reproduction
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase108/verify_restoration.py
sha256sum -c SHA256SUMS_PHASE107
```

The independent replay script checks the shipped one-round and interrupted two-round checkpoints, not the optional fresh reproduction directory. Reproduction of exact values depends on the same runtime, fonts, and geometry libraries.
