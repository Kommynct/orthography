# Phase 104 — native restoration and observer corrections

**Result:** four-identity native fixture improved from the Phase103 maximum positive residual of **0.1743236075** to **0.0149255800**, with two remaining group violations. Independent uncached evaluation confirms all 115 constraints. Strict comparison against the original seed-102 fixture accepts the improvement without regressing any constraint beyond its original allowed limit. Complete feasibility remains false. No alphabet was generated or qualified.

This bundle is self-contained: Phase99 base, Phases100–103, and the current changes. All 108 historical Python sources remain unchanged. Begin with `PHASE104_START_HERE.md`.

## What actually went wrong

### Local native probes spent most of their norm on ineffective variables

At initialization, each identity had 45 continuous scalars in the probed blocks, but only 18 affected native geometry. Unused node positions/widths, inactive-edge bends, angles at nonsmooth nodes and unchanged-sign smooth logits accounted for the other 27. Across four identities, **108 of 180 scalars were native no-ops**. Adding 0.25 to all 108 simultaneously changed none of the 230 legacy and anchored residual values.

The new live masks include coordinates and widths of used nodes, active endpoint bend controls, and tangent angles only when the native renderer actually uses them. Shared tangent relations remove the corresponding bend variables from continuous probes. Hard relation activation remains a discrete concern. This prevents invisible coordinates from consuming the local step budget; it does not restrict the intended production search space to a fixed morphology.

Evidence: `constraint_audit.json`, `constraint_audit.md`, and `solver_regression.json`.

### The minimax LP could choose zero movement while useful progress remained

For residuals `(0.1, 0.09-x)`, the historical LP has the same optimum worst violation, 0.1, for both zero movement and useful positive movement. HiGHS returned zero. The replacement solves two ordered subproblems: minimize maximum positive violation, then minimize remaining positive slacks while retaining that maximum. The regression reduces positive sum from **0.19 to 0.10**, with the maximum unchanged at 0.1. A separate coupled fixture requires both blocks to move and produces `[0.2, 0.2]`.

The new trust bounds apply per identity within one LP over all named constraints. No individual glyph alternative is independently accepted. Joint optimization means that every proposed state is evaluated against the entire set; it does not require every identity to move on every iteration.

The earlier Phase103 interpretation also overstated continuous movement: its saved coordinates changed only in identity 0. All four changed edge gates. The current fixture has measurable coordinate changes in all four identities, but that fact alone is not proof of good joint generation.

Evidence: `restore_joint.py`, `constraint_audit.json`, `solver_regression.json`.

### Native path witnesses appeared discontinuously, invalidating the LP prediction

The first new LP predicted maximum residual **0.090305** from a baseline **0.174324**. Exact full, half and quarter steps instead produced **0.215089**, **0.198150** and **0.239851**.

The quarter step gives a precise causal example. In identity 3 at blur sigma 2.5, five extra thresholded mask pixels changed skeleton length from three to five pixels. The legacy extractor has a hard minimum path length of five. It therefore changed from no path evidence to two reversed path witnesses, each with weight one. Pair `0/3` similarity rose from **0.899127 to 1**, and the family constraint for `[0,1,3]` worsened. The edge gates did not change. The full step additionally changed which family was worst.

Thus a smooth secant approximation was being trusted across hard feature births and changing worst witnesses. The same finite-difference probes already contained useful exact descent directions, but the old restoration loop discarded them after forming derivatives.

The replacement retains useful measured directions, combines them into a proposed whole-system state, and runs every native constraint again. In the causal replay, combining useful directions for identities 0 and 1 reduced the maximum to **0.152108694** and squared positive sum to **0.034565437**. Forcing all four blocks to move made the result worse. This fallback reuses derivative measurements in continuous graph parameter space; it is not a fixed glyph catalog or a population of finished alternatives.

The fallback handles a demonstrated solver failure. It does **not** repair the legacy path observer's perceptual interpretation. General original-branch tracking and significance of unmatched geometry still need work. Legacy constraints were retained in this experiment so numerical progress cannot be attributed to relaxing them.

Evidence: `model_audit.py`, `model_audit.json`, `model_audit.md`, `model_audit_states.npz`.

### Hole registration confused an unequal-area merge with a surviving original hole

The cycle diagnostic used IoU both to measure match quality and to identify ambiguous lineage. Two original holes of 816 and 112 pixels merged under blur. The merged hole covered **99.51% and 98.21%** of the originals, but the IoUs were **0.8620 and 0.1170**. The existing 0.2 cutoff saw only the larger original and incorrectly called the merged structure persistent.

The corrected diagnostic keeps IoU for match quality and separately computes overlap divided by the smaller region area for lineage. A valid correspondence must be one-to-one in both directions. Merge/split evidence remains explicit. The causal fixture changes registered counts across four scales from **`[2,1,1,1]` to `[2,0,0,0]`**. Stable rings and attached-spur tracks remain unchanged.

All **4,410 pairs** from four rejected alphabets and three exact conventional font families were rerun. All **17,640 channel values** remained identical: those retained examples do not contain this particular ambiguity. This is a causal registration correction, not a claimed increase in ring-detection sensitivity. Optical and legacy structural channels still observe merged shapes; loss of provenance is not treated as proof of visual separation.

Evidence: `observer_registration.py`, `observer_regression.py`, `observer_validation.json`, `observer_audit.md`.

## Native results under unchanged fixture thresholds

Residuals at or below zero satisfy a constraint. These values are experimental surrogate residuals, not probabilities of reading errors.

| State | Maximum positive residual | Positive constraints | Strict comparison to original fixture |
| --- | ---: | ---: | --- |
| Phase103 saved state | 0.1743236075 | 7 | Rejected |
| Phase104 linear-only experiment, eight rounds | 0.1174136897 | 3 | Rejected |
| Phase104 continued experiment with measured fallback, ten rounds | 0.0149255800 | 2 | Accepted improvement; still infeasible |

The linear-only experiment used 302 native evaluations, including initial/import verification. The continued experiment used another 390, including initial/import/eligible-state verification. These are successive experiments with different budgets, not an equal-budget speed comparison or a claim of global optimization. Full trajectories and the preserved linear-only source are included.

The remaining violations are:

| Constraint | Residual |
| --- | ---: |
| Three-identity whole-ink family | 0.014925579995630267 |
| Three-identity shared-path family | 0.012710364125732232 |

Every individual pair constraint passes; the worst pair residual is **−0.0548576154**. Every optical pair constraint passes; the worst optical residual is **−1.4487239621**. The two family constraints still block feasibility. This is exactly why checking pairs alone cannot establish that a collection is acceptable.

Independent original, uncached evaluation reproduces both complete legacy and anchored residual dictionaries exactly. Increasing curve sampling from 65 to 129 changes mean raster coverage by at most **0.00003591954** for an identity; the same two positive family residuals remain. This is a polygonization sensitivity check, not certified cubic export.

Evidence: `linear_only/native_validation.json`, `restored/native_validation.json`, `native_recheck.json`.

## Whole-set load protection was mathematically redundant

Another substantive policy flaw appeared during the audit. The fixture uses pair caps of 0.9 and rival-load caps of `n × 0.9`, with load defined as the sum of fourth powers. Once all pair caps pass,

\[
\sum_{j\ne i} s_{ij}^{4}\le(n-1)\,0.9^{4}<n\,0.9.
\]

The load constraints therefore add no protection after pair constraints pass. This is true for every positive set size, not just this four-identity fixture. At 36 identities, the maximum permitted load is **22.9635**, below the configured **32.4** limit.

`policy_guard.py` now rejects such redundant load policies when checking production policy adequacy; the independent native validator invokes it and reports failure. Controlled fixture thresholds remain unchanged. No replacement threshold was invented merely to produce a pass. Nonredundancy is a necessary mathematical check, not perceptual calibration.

Evidence: `constraint_audit.json`, `policy_guard_validation.json`, `native_recheck.json`.

## Evaluation and continuation reliability

`fast_native.py` reuses exact raster descriptors, ordered pair evidence and per-identity optical bases. Legacy and anchored path extraction share their results without module-global monkeypatching. Complete scene enumeration, Gram arithmetic, reduction order and witness tie handling remain unchanged. Geometry construction/rasterization failures are distinguished from observer failures; unexpected observer errors propagate.

Nine-state timing was **7.638 seconds uncached versus 4.324 seconds cached**, or **1.77×** on this machine and test sequence. Across local, joint, topology, repeat and eviction cases, **2,990 float64 residual values** were byte-for-byte identical, as were constraint ordering and complete context witnesses. Empty geometry and exact copies remain rejected. Timing is not a production-scale performance guarantee.

The restoration checkpoint now includes parameters, original/imported states, named residuals, RNG state, next radius, counters, history, source/policy/runtime fingerprints, and an independently retained eligible state. Writes are atomic. The live native model is restored to accepted working parameters after rejected probes.

Retaining the earlier eligible state matters: one experiment reached a lower maximum of **0.1174137** by introducing a forbidden pair regression. Its earlier eligible state at **0.1478003** must survive. Regression tests confirm it survives save/resume.

Two uninterrupted native rounds and one round followed by resume then another round produce identical parameters, both residual dictionaries, RNG, radius, configuration, serialized history, retained commit and **29 algorithm evaluations**. Resume performs three verification evaluations when an eligible snapshot exists. Twelve malformed-array or fingerprint cases are rejected. These tests cover array dimensions/finiteness and source/policy/runtime identity; they do not establish exhaustive validation of every scalar metadata field. The independent handoff validator additionally checks trust radii and counters in the delivered checkpoint.

Evidence: `fast_native_validation.json`, `evaluator_audit.md`, `solver_regression.json`, `solver_regression_resume_checkpoint.npz`.

## Scope and next boundary

No new alphabet, font binary, human reading result, Bayesian common-cause model, or validated 36-identity generator is delivered. The native fixture still has fixed five-vertex capacity, no active filled-region search or graph growth, and immediate gate-only topology trials. The corrected cycle observer remains diagnostic. Original branch correspondence, unmatched-structure significance, defensible whole-set policy, complete native/export checks and contextual reading validation remain outstanding.

The next alphabet must still start as 36 unfinished graphs with coupled constraints from their first construction step, not as a selection from independently finished glyphs. Prior alphabets and these four test identities must not become production seeds. The comparison of academic approaches is retained in `phase96/REPORT.md`; this phase makes specific implementation corrections rather than claiming to reproduce those models.

## Reproduce

Use the observed dependencies in `environment.json` and `requirements.txt`, from archive root. Full source, data, checkpoints and a journal are included.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/constraint_audit.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/observer_regression.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/test_fast_native.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/solver_regression.py --native-resume
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/validate_native.py
```

To reproduce the final continuation from the retained intermediate experiment:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/restore_joint.py --rounds 10 --import-state phase104/linear_only/native_checkpoint.npz --eligible-state phase104/linear_only/eligible_checkpoint.npz --output phase104/reproduced --radius 0.5 --progress
```
