# Phase 101: structural correspondence and native feasibility restoration

**Still blocked for another alphabet.** No 36-identity geometry generated; no earlier glyphs used as construction seeds. All native construction experiments here have four synthetic identities only. Existing geometry, audit and negative fixtures remain unchanged. Reading fluency first, density secondary; no new claim of learned-reading superiority.

## Structural observer

`common_structure.py` computes medial-graph correspondence at 0, 0.6 and 1.2 cell-unit blur. It retains weighted medial arc-length samples, matches whole clouds under a single shared rotation/reflection per comparison, and measures a cycle-bearing medial core separately from unmatched branches. Core evidence does not require a pure ring. This is an approximate common-cause structural model, not full Bayesian inference or exact mass transport. Its 2-core can include bridges between cycles; alignment is discretized, and a max across blur scales can still overemphasize degraded features. Missing observations are separately recorded, not treated as positive evidence of distinctiveness. The new observer is evaluated separately from Phase100 and legacy Phase97; it is not a validated replacement release gate.

`audit_structure.py`: 4,410 pairs (four rejected alphabets and three conventional controls), frozen historical labels, control-only 90th percentiles of positive channel values, leave-one-font-out references. Phase99: all 105 ring pairs have observed cycle evidence; 15/105 flagged by the two new cycle channels, versus 0/105 flagged by Phase100's enclosure channels. The new channels fail to detect any of the 15 Phase95 j/x/4/5/6/7 pairs at their reference flags. The new observer flags t/9 from Phase99, previously missed by Phase100. Conventional controls also flag 8–21 of 78 ring pairs, so the ring diagnostic alone has poor specificity.

`legacy_regression.py` preserves Phase97's frozen 10-channel reference diagnostic. Combining flags as an independent diagnostic, not an optimization reward, recovers 13/15 of Phase95's specified group (Phase97 12, Phase100 5, Phase101 new channels alone 0). Phase94's specified 15-member ring group: 67/105 (legacy 47, Phase100+101 54). Phase93 i/6/1 and p/x/y: 3/3 each. Phase95 c/d/v: 3/3. But the union also flags 218–223 of 630 pairs in the conventional controls. These are **not human confusion labels**, and not measured false positives. Broad sensitivity is not enough: correspondence needs better discrimination and held-out unfamiliar-shape validation, rather than simply accumulating channels or lowering thresholds. The original Phase97 regression must not be removed.

## Contextual witnesses and restoration

`witness.py` differentiates the actual finite-grid worst-context witness using separable Gaussian filtering, scene assembly and bilinear displacement. On 40 independent synthetic witness comparisons the maximum error against Phase100 exhaustive Gram results is 9.16e-16; nonzero gradient norm 0.02184. This does not differentiate the discrete argmin; re-scan exact contexts to refresh witnesses. Known-flank finite-grid model limitations still apply.

`restoration.py` adds an internal minimax feasibility-restoration phase. The Phase100 rule that every positive residual must decrease on every step can block progress at a conflict. Working iterates may temporarily trade violations while reducing the largest positive residual, but a committed state still requires the old noncompensatory acceptance check against the starting state. The local linearization uses joint directions, an L1 trust region and exact reevaluation. A two-variable synthetic fixture reaches zero residual after five steps, four of which are not commit-eligible. Existing 36-way LP regression passes. This is a solver component test, not a general convergence proof.

`test_native.py`: gradient-guided directions from exact contextual witnesses and relaxed structural residuals, with broader finite-difference probes (epsilon .4, radius 1). The four-identity native fixture still fails to find a step: initial maximum residual .25, 11 exact evaluations, no commit. All six pairwise path matches equal 1 because the hardened skeletons contain highly similar straight paths. A continuous local step is not sufficient when topology itself needs to change.

## Joint topology continuation

`continuation.py` tests directly optimizing all latent graph parameters from hard-empty initialization. The first experiment (retained `continuation_empty_failure.json`) left all native graphs empty: normalized contextual distances distinguish arbitrarily faint ink, and annealing rewards inactive adjacency. Added individual absolute contrast, ink area and an existence constraint on at least one active primitive. The second run (`continuation_soft_validation.json`) activated all four graphs at step 50, but each had a single edge throughout and no native checkpoint passed. This shows soft inactive geometry was hiding structural repetition.

Added straight-through hard adjacency during the forward computation, with soft gradients for gate changes (`stable_paths.py` also bounds the square-root derivative). This allowed multi-edge structures but repeatedly triggered native smooth-node cusps. Fixed a separate mismatch: hard forward and native smooth-node eligibility now agree, and a chosen shared tangent axis is projected into a valid opposite-ray orientation when necessary. This does not forbid smooth nodes or prescribe a fixed family; degenerate coincident rays are still invalid. In the final run every recorded native checkpoint after activation is valid under the existing Phase100 native renderer. Last recorded step 250 of 260; process terminated by container time limit before final summary. `continuation_validation.json` reconstructed from the actual flushed log, explicitly marked incomplete. At step 70 active edges [3,3,2,1], worst residual .19666; at step 250 [5,5,3,1], worst residual .23683, 14 positive constraints. No feasible native checkpoint. Hardening feedback improves topology exploration but the proposal objective still fails to drive all exact structural violations. No production solver claim. All fixture thresholds and annealing settings are experimental, not human calibrated.

## Next blockers

- Use the actual native structural witnesses, including unmatched graph structure and persistent evidence, to drive continuation instead of a surrogate that can be locally satisfied while exact residuals remain positive. Do not simply add more shape-channel flags. Need a better common-cause model with alignment, significant unmatched mass, and a reference-specificity check; full Bayesian skeleton inference remains unimplemented.
- Complete topology/face activation, geometry validity (clearance, redundant strokes, coherent junctions) and certified delivered outline export for the new graph schema. The continuation tests activate strokes only; native Shapely unions remain sampled approximations, not completed cubic export.
- Achieve feasible small native graph fixtures under independently rechecked constraints, then scale up. Existing 36-way abstract solver regressions do not certify this. Retain optical/lexical and copy/blank independent checks on later delivered geometry. No new full alphabet or new generic human testing until the observer and native solver are ready.

## Reproduction

Overlay this archive on Phase99 results plus Phase100 overhaul. Use already installed NumPy 2.3.5, SciPy 1.17.0, PyTorch 2.10.0+cpu, scikit-image 0.26.0, Shapely 2.1.2. No packages installed. Exact conventional font names checked. Run from archive root:

```
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python phase101/audit_structure.py
python phase101/legacy_regression.py
python phase101/witness.py
python phase101/restoration.py
python phase101/test_native.py
python phase101/continuation.py
```

The final continuation is the most expensive test; allow adequate CPU time. Earlier continuation snapshots and logs are negative diagnostic fixtures only. Do not execute any old alphabet generator as fallback. No fonts or glyph programs are bundled in this incremental archive.
