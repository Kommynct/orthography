# Phase 100: architectural overhaul, no synthesis

Status: **not ready for another alphabet**. Implemented and tested replacement components; no 36-glyph geometry was generated, no prior glyphs used as seeds. Four old rejected alphabets were loaded only for diagnostics, alongside three conventional controls. Objective remains fully learned reading fluency first, density second. No learned-reading superiority is established.

## Source changes

| Phase 99 defect | Phase 100 implementation | Remaining limitation |
|---|---|---|
| Independent proposals selected jointly | `joint_graph.py` holds all identities' coordinates, adjacency, widths, cubic controls, tangent and fill variables in one continuous parameter space. Hard initialization has no active geometry. `relaxed_structure.py` differentiates shared edge/path relationships across every pair from the first soft step. Graph capacity can grow. | Small synthetic graph regression only. No production 36-glyph topology continuation yet. Soft adjacency hardening is discontinuous. |
| Inset ring operator favoured | Filled regions have independently activated arbitrary graph-cycle boundaries; edge strokes can be removed without removing a filled region. No inset-ring primitive. | Cycle discovery uses a fundamental cycle basis, not exhaustive face construction. Round caps remain in native renderer. |
| Smudged junctions / poor tangent relations | Explicit independently variable cubic handles and radii; optional shared tangent axis, opposite-ray check at smooth junctions. | No complete geometric clearance/redundancy constraint or certified cubic-outline export for new graph schema yet. |
| Counter interior rather than shared enclosing motif | `observer.py` describes enclosing bands and hole contours at absolute contrast thresholds and physical blur scales, plus whole shape and shared paths. `family.py` scans arbitrary high-cohesion subsets. | Still misses many individual rejected pairings; family search is heuristic, and observer can overemphasize coarse-scale skeletal similarities. |
| Pixel-dominated compensatory score | `gate.py` keeps independent pair, identity-load, group, optical, visibility and blank constraints; no cross-channel scalar acceptance. | Experimental thresholds not human-calibrated. This stringent non-regression rule may stall. |
| Missing evidence | Explicit observation mask; whole silhouette required, optional absent motif does not prove separation or compensate another channel. | Distinguishing genuinely absent features from unresolved small or degraded features requires more work. |
| Position fixed in recognition | `context.py`: exact finite-grid Gram calculation with all left/right contexts, equal nuisance access for target/rival and separate global/center translations. Worst pair and contextual witness retained. | Known flank identities, finite translations only; no continuous uncertainty, open word segmentation, transpositions or full visual-span model. |
| Joint solver accepts aggregate gain despite pair regression | `trust_region.py`: direct joint native parameter step via locally linearized constraint LP and atomic exact recheck. `gate.compare` prohibits any increase in a positive violation or newly violated feasible constraint. | Local finite-direction method may have no feasible improving direction; native small test did not find a step. No global convergence claim. |

## Validation findings

`validation.json` contains 4,410 pair comparisons (7 alphabets x 630), five evidence channels, three contrast levels, four blur scales. The 90th percentile of observed positive conventional similarity is only a diagnostic flag, not a validated human confusion threshold. Every Phase 99 ring pair has measured enclosing evidence (105/105). Nevertheless, zero of those 105 pairs exceed the new per-pair enclosure flag. The new observer flags 5/15 of Phase 95's j/x/4/5/6/7 pairs, worse than Phase 97's earlier combined observer (12/15 with its different reference flag). Do not discard that earlier regression. Individual discrimination is not fixed.

Family-level evidence is useful independently: the 15-member Phase 99 ring family found by the scan has enclosure mass cohesion 0.660096, versus maximum found conventional 15-member cohesion 0.580121. Phase 94's specified 15-member rejected ring group has cohesion 0.734117 on this channel. The scan finds 19 above-reference channel/size cluster constraints in Phase 99. It also finds substantial shared-path concentration, but some path similarities arise from coarse blurred skeleton simplification. These are evidence of family recurrence, not proof of human recognition error. The named Phase 95 six-member group does not exceed the strongest found conventional group of that size. Do not tune a quota on rings or hooks to force this result.

`context_validation.json` gives finite-grid stress for Phase 99 and three controls, matched line pitch (actual advances differ), at sigma 1.2 and 2.5. Every left/right context includes all 36 identities and blank: 37^2 contexts, 37^2 directed center pairs, nine offsets per hypothesis, two modes. The implementation exploits symmetry; within this discrete model it exhaustively considers offsets. Aligned parity versus Phase85 is within 1.6e-15; brute-force small case parity 8.9e-16.

| Sigma 2.5 | Known position | Global uncertainty | Relative-center uncertainty |
|---|---:|---:|---:|
| Phase 99 | .013996 | .011202 | .001818 |
| DejaVu Sans Mono | .004234 | .003944 | .003869 |
| Liberation Mono | .003802 | .003545 | .003452 |
| Noto Sans Mono | .003941 | .003703 | .003591 |

Phase 99's worst center pair is k/m; 54 of 630 pairs fall below its previous aligned worst-pair margin. All 15 Phase 99 counters disappear at absolute half contrast under sigma 2.5; conventional counters also disappear under this diagnostic, so it is not by itself a rejection gate.

## Tested solver components

`regression_results.json`: all 36 isolated changes in an abstract coupled regression rejected, all-36 coordinated transaction accepted. A separate LP trust-region regression recovers the simultaneous 36-variable move. Both are synthetic solver tests, not 36-glyph geometry generation. Compensating regressions rejected; below-pair-cap family found; all four synthetic graph identities received gradient updates. Native empty initialization, standalone filled region and growth, shared tangent with zero cross-product error, cusp rejection, duplicate export rejection passed. Four-identity native assessment returned 115 finite constraints. Raster directional derivative agrees with finite difference to approximately 2e-14. Direct structural path gradient is nonzero for all four synthetic graph identities (`native_step_test.json`); native trust-region test did not find an acceptable step with two random directions. This is a real unresolved optimization problem, not success.

## Reproduction

Overlay this archive at the root of `phase99_results.zip`. Existing Phase85/92/93-99 source, negative fixtures and independent audit tests remain unchanged. All Phase100 code uses the already installed NumPy 2.3.5, SciPy 1.17.0, PyTorch 2.10.0+cpu, scikit-image 0.26.0 and Shapely 2.1.2; no new packages. Fontconfig exact family names checked by `validate.py`; no fonts bundled. From root:

```
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python phase100/test_overhaul.py
python phase100/trust_region.py
python phase100/validate.py
python phase100/audit_family.py
python phase100/audit_context.py
```

The first two tests are fast. `validate.py` uses cached matrices if present; remove phase100/matrix_*.npz to rebuild. `audit_family.py` and `audit_context.py` rebuild their results. Run old independent audits only on delivered outlines from future candidates. Do not use the old generator as a fallback.

## Synthesis remains blocked

Before another full alphabet: improve correspondence using significant unmatched structure after common-cause alignment; validate against all named groups and independent controls (including prior observer regressions), distinguish unresolved evidence from actual absence, and integrate structural/context witnesses into soft-topology continuation rather than just final hardening. Complete native geometry validity and outline export, and exercise joint feasible directions in small graph subproblems. Keep independent exhaustive optical and lexical audits and actual rendered chart review. No artificial motif quotas, no manual glyph design, no new generic human testing, no reused glyph seeds. This phase is a tested partial overhaul, not a qualified generator or a release candidate.
