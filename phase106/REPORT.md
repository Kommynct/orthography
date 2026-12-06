# Phase 106 — native outline correspondence and rendering-envelope transactions

**Decision:** no new alphabet, no change to existing policy caps, no promotion of an infeasible fixture. This phase makes finite-condition evaluation part of joint transactions and prototypes a geometry-native alternative to the sampling-sensitive binary skeleton. The new structural diagnostics are not a calibrated observer or a release gate.

## 1. Isolate the failure before blur

The Phase105 report identified unstable original skeletons for the same geometry. `polygon_coverage.py` computes the area of each hardened native polygon intersected with each pixel square, using GEOS in floating point. It does not infer area from a subpixel point grid. It is exact for the polygon representation up to numerical error, not a certified integral of the underlying cubic strokes. The native curve polygonization remains at 65 samples per active edge.

Analytic rectangle and hole tests pass. Area is conserved to at most 4.98e-14 physical square units across the seven tested phase offsets of the comparison fixture. The 16-condition uncached replay in `audit.py` reproduces every one of 1,840 residuals from the cached evaluator exactly, and all 1,035 historical nine-condition residuals exactly, in the current runtime.

The four-identity pair 1/3 at zero offset has these original-support scores, all at zero blur:

| Coverage method | Score |
|---|---:|
| Point samples, 4 per pixel axis | 0.831058535 |
| Point samples, 8 | 0.917459037 |
| Point samples, 16 | 0.816485208 |
| Polygon-area integration | 0.816485208 |

Even using polygon-area integration alone, the seven phase offsets give retained-path scores **0.815085890 to 0.914207467**. All seven witnesses occur at zero blur. The original thresholded medial graph is the remaining source of instability; reducing numerical coverage error does not resolve it.

`phase_bounds.py` provides a geometric coverage interval for each translated pixel in a rectangular neighborhood. A shifted square contains the common inner rectangle and lies in the outer rectangle; additionally, the change from nominal coverage is at most the one-sided lost square area divided by pixel area. Positive Gaussian convolution preserves the componentwise interval. It checks 5,313,600 values at 75 sampled phases, four blur scales, four identities, with zero observed interval violations. Floating-point tolerances are explicit. For a shift of only +/-0.01 physical units, the unblurred threshold has 5, 8, 6 and 8 ambiguous pixels, respectively. At +/-0.0625, those counts become 25, 31, 40 and 42. This is a conservative mask-ambiguity bound, not a continuous bound on downstream graph correspondence or human confusion.

## 2. Finite conditions inside transactions

`envelope.py` preserves all nine Phase105 conditions and adds seven polygon-area counterparts at the same offsets. For each proposal, all 115 named legacy constraints remain independent. For a constraint k, its finite envelope is the maximum signed residual over the 16 conditions. A transaction may decrease a positive envelope residual only without increasing any other positive envelope residual or introducing a new violation. A conclusive envelope regression in one condition can reject a proposal early; an accepted proposal must complete all 16 conditions. The controller checks the policy-derived constraint key set. A dense joint direction touches each of the four existing parameter blocks, but these are fixed-topology fixture identities, not free production glyphs.

The expanded baseline has four violated constraints rather than three:

| Constraint | Worst residual | Case (zero-based) |
|---|---:|---:|
| cluster/whole_ink/3 | 0.036732567 | 6 |
| pair/shared_path/1/2 | 0.102796092 | 4 |
| pair/shared_path/1/3 | 0.007295017 | 11 |
| cluster/shared_path/3 | 0.135791222 | 8 |

The new pair violation occurs under exact polygon-area integration at offset (0, 0.125). The old maximum envelope is unchanged, illustrating why checking the largest scalar alone misses new failure modes. `test_envelope.py` also independently replays the rejected Phase105 nominal candidate under all 16 conditions, verifies its original nine values, rejects the actual candidate, rejects synthetic compensatory and missing-condition examples, and checks the early-rejection witness.

Two bounded runs: `native` completed eight trials; `native_small` completed four trials before the command timed out. All 12 completed trials were rejected, and no new checkpoint qualified. Both retained the original comparison state. Even the 0.0175 parameter-step trial violates pair/shared_path/1/2. This is evidence of a difficult and discontinuous local restoration problem, not a proof of infeasibility. Random dense polling is still a limited search, not a global constraint solver. The controller saves a checkpoint and report after each completed trial; seed, RNG state, source fingerprint and matrices are included. An explicit resume API is not implemented for this new controller. Historical resumable code is unchanged.

Evidence: `native/report.json`, `native_small/report.json`, `envelope_validation.json`, `rejected105_replay.npz`, `audit.npz`. The acceptance rule applies to the finite envelope, not every individual condition independently, and does not certify unsampled phases. The Phase105 retained/observed and new native correspondence channels remain diagnostics; the legacy gate is not silently replaced or relaxed.

## 3. Geometry-native medial correspondence prototype

`boundary_medial.py` constructs an approximate medial graph directly from the native polygon boundaries rather than from thresholded raster images. Boundary sites are sampled by arclength; finite Voronoi ridges inside the polygon are retained. The open-path experiment applies numerical clearance and opposing-contact filters, takes all endpoint/junction landmarks plus a farthest-point sample, and compares normalized chord signatures of their shortest paths. The local origin removes absolute translation. There is no blur model and no exhaustive correspondence guarantee. The inherited kernel width, the opposing-contact cutoff and the boundary sampling density are experimental, not human calibrated.

For the fixture pair 1/3:

| Boundary site spacing | Native path similarity | Translated geometry score |
|---|---:|---:|
| 0.60 | 0.820865543 | 0.820865543 |
| 0.30 | 0.819787721 | 0.819787721 |
| 0.15 | 0.820911505 | 0.820911505 |

The range is 0.001123785 in this particular fixture, versus 0.099121577 in the area-integrated raster retained-path diagnostic over grid phases. These are different representations and scores; this comparison demonstrates a promising numerical property, not interchangeable perceptual metrics or reading improvement. The translation test uses one fixed shift; general rotation, arbitrary geometry, polygonization and boundary-density stability need more tests.

## 4. Closed cycles must not inherit open-path pruning

An analytic ring and the same ring with an attached stroke demonstrate why shortest paths alone cannot capture the whole closed motif: open scores are 0.6570 to 0.6917 across three spacings, whereas the independent closed-ridge shape score is 0.999979 to 0.999994. These scores are not probabilities. `medial_cycles.py` extracts closed ridge paths and separately compares cyclic chord signatures, independent of open-path scores. Closed-cycle extraction from the filtered graph initially found only 12 of 15 actual Phase99 native holes: b, w and y had broken cycles. That failure is saved in `medial_regression_filtered.json`.

The correction uses unfiltered interior ridges for cycle extraction and verifies every accepted cycle against a unique actual polygon hole; ambiguous or missing correspondences do not imply separation. Shape correspondence is separate from mass. The unfiltered ridge mass is explicitly diagnostic because weak boundary-induced branches can inflate its denominator. Fundamental cycle basis extraction is incomplete for general multi-cycle graphs.

Reconstructed historical **native programs** for Phase95 and Phase99 using the archived geometry renderer, not the delivered cubic exports. Evaluated all 1,260 unordered pairs across the two banks, using spacing 0.30. Findings:

- Phase95 j/x/4/5/6/7: all 15 open-path scores available; median 0.752274 (range 0.657643–0.813179), versus median 0.646577 for the other 615 pairs. Distributions overlap, so this does not establish a suitable separation threshold or pair detection recall.
- Phase99: all 15 native hole-bearing identities registered (previous prototype 12), making 105/105 ring pairs available (previous 66/105). Median closed shape similarity 0.882861, range 0.561487–0.980265. Presence of evidence is not the same as correctly flagging similarity. No non-ring pair has two closed-cycle witnesses. Open-path scores alone rate the ring group below the other pairs, further demonstrating the need for separate cycle evidence.
- Both original failed alphabets remain rejected. No conventional-font control matrix was generated for this new observer. No calibrated specificity, sensitivity, family rejection, or human performance claim follows.

Evidence: `boundary_medial.json`, `medial_regression_filtered.json`, `medial_regression.json`, and corresponding scripts.

## 5. Continue from these boundaries

First test the native outline observer on the three conventional controls and the earlier rejected Phase93/94 banks, adversarial translation/rotation/reflection, contour sampling and multi-cycle/branch fixtures. Detect shared substructures without converting unavailable evidence to a pass. Preserve observed blur collisions and full-gray optical/contextual measurements as independent vetoes. Test whether native ridge geometry is robust under small *shape changes*, not just translations. Use measured native correspondence to derive jointly coupled feasible directions; integrate full rendering envelopes into restoration. Do not lower thresholds just to pass a fixture. Nonredundant whole-set rival policy, free topology and 36 jointly unfinished identities remain outstanding. No new human testing or production generation until a promising observer and construction pipeline exist.

## Reproduction and integrity

The archive is self-contained through Phase106. All 719 files listed in SHA256SUMS_PHASE105 passed hash verification. No old source changed. Current runtime in `environment.json` differs in Python version from Phase104, but all historical sampled residuals reproduced exactly. No new package installed.

Run from archive root (one thread, existing environment):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase106/envelope.py --budget 8
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase106/audit.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase106/phase_bounds.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase106/boundary_medial.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase106/test_medial.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase106/test_envelope.py
```

The smaller-step experiment was invoked with `--budget 12 --seed 1061 --step .035 --output phase106/native_small`, interrupted after four recorded trials. These are numerical research fixtures only.
