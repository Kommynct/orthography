# Phase 105 — path provenance and sampling rejection

**Finding:** earlier similarity evidence could invent original path support, suppress collision evidence through decoration, and reward changes that worked only at one raster alignment. The new registered-path implementation fixes the demonstrated ancestry errors. A separate evidence contract preserves observed collisions. The sampling transaction guard rejects the latest nominal solver improvement because all three failing constraints worsen across the tested rendering conditions.

**Status:** no new alphabet. No production threshold changed. The four synthetic native identities remain regression fixtures. Neither the previous Phase104 state nor the new Phase105 states are feasible or qualified for production.

This archive contains the complete prior source and evidence through Phase104 plus Phase105. Begin with `PHASE105_START_HERE.md`. Historical reports retain their original conclusions; this report supersedes their narrower claims about sampling stability.

## 1. Exact path failure and implemented correction

The legacy extractor discarded paths shorter than five raster pixels or 20% of the surviving medial graph. It then normalized accepted path lengths by that surviving graph. A tiny fragment could therefore cross the eligibility cutoff and immediately acquire mass 1.

The saved Phase104 causal replay isolates that sequence. In identity 3 at blur sigma 2.5, five changed threshold-mask pixels increase a three-pixel skeleton fragment to five pixels. The old representation changes from absent path evidence to two reversed, full-mass witnesses. Pair 0/3 similarity jumps to 1 even though the native edge gates remain unchanged. The optimizer's local linear prediction crosses a discrete observation birth.

Phase102's total-length correction does not solve ancestry. It multiplies by the current/original medial-length ratio without matching individual geometry. Disconnected disks demonstrate the failure: original skeletons contain no medial edges, blur joins them into a long path, and the protected division followed by clipping still assigns full original support.

`registered_paths.py` replaces that inference with explicit correspondence:

1. Original and observed ink components retain physical coordinates and overlap lineage. Merged, split-ambiguous and newly born components cannot claim a one-to-one original path.
2. An injective assignment maps eligible current medial nodes to original nodes; unmatched nodes remain unmatched. Eligibility uses the original ink distance transform's stroke-support radius.
3. Each registered current edge carries an explicit original graph route. The original route must be locally supported along that observed edge. Reused original edges and incoherent source walks are rejected.
4. All connected node-pair shortest paths are enumerated, including short fragments. The five-pixel and surviving-fraction cutoffs are removed. Actual polylines supply the signature, replacing the previous one-pixel polygon simplification.
5. Retained mass uses `min(unique original length, supported current length) / fixed original total length`. Unsupported geometry cannot inflate that numerator.

The Phase104 three- and five-pixel fragments are now both observed. Their largest original-support fractions are approximately **0.135925 and 0.274083**. The complete registered pair 0/3 score changes **0.896830 to 0.901388**. No absence-to-full-mass transition remains in this causal replay.

The observer returns two separate channels: **retained original support** and **observed path similarity**. Missing correspondence has score `None` and an explicit unavailable state. It never becomes numerical evidence of separation. Every available winner includes current/source coordinates, components, edge identities, lengths, scale and matching kernel.

Evidence: `REGISTERED_PATHS.md`, `registered_paths_validation.json`, `path_counterexamples.json`, and `path_registration_review.json`.

## 2. Why retained support cannot be the only gate

The disconnected-disk pair now returns **retained `None`, observed 1**. That is deliberate: no original path survived, but the observer still sees matching paths after blur. Removing unsupported ancestry must not remove the observed collision.

A second counterexample exposes denominator dilution. Adding six thin peripheral lines increases original medial length from **27.7071 to 204.7071 physical units**. At all three nonzero blur scales, thresholded masks remain identical to the plain bar. Retained pair score falls to **0.379616**, while observed score stays **1**. Grayscale arrays still differ; the test does not establish human perceptual identity. It establishes that extra original complexity cannot certify separability.

`path_evidence.py` therefore requires both channels. It computes separate residuals without compensation or averaging, preserves unknown evidence, and flags an observed collision independently of the retained score. Its regressions use the actual saved disk and decoration examples. Retained-only input and conversion of unavailable evidence to zero are rejected. The 0.9 caps used in these regressions are explicit experimental fixture values, not calibrated production thresholds.

Independent checks examined **31,912 retained paths across nine fixtures** for injective assignments, unique source edges, coherent source walks, length conservation, geometric support and exclusion of unsupported segments. A connected C-shaped closure is particularly useful: component lineage remains one-to-one, yet the new shortcut still fails local original-route support.

Exact signature dominance and mass upper bounds reduce pair-search work. Independent brute-force evaluation matched the optimized search in **28 comparisons**, including reversed pairs, absent retained evidence, self-pairs and rejected Phase95 `j/x`, Phase95 `4/7`, and Phase99 `a/o`. Maximum score error was **zero**. These are correctness checks for this representation; they do not establish perceptual calibration or complete correspondence recall.

Evidence: `path_registration_review.md`, `path_pruning_validation.json`, `path_dilution_audit.json`, and `path_evidence_validation.json`.

## 3. Full rejected/control characterization

All **4,410 unordered pairs** were evaluated across four rejected 36-identity banks and three exact conventional font families. Both new channels were available for all pairs after pooling their observed scales. This does not mean every identity retained a path at every scale; per-scale loss and unregistered observations remain in the detailed records.

| Bank | Pair count | Retained median | Retained maximum | Legacy exact-1 pairs | Retained exact-1 pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rejected Phase93 | 630 | 0.750373 | 0.976972 | 7 | 0 |
| Rejected Phase94 | 630 | 0.688467 | 0.887542 | 15 | 0 |
| Rejected Phase95 | 630 | 0.691505 | 0.921446 | 15 | 0 |
| Rejected Phase99 | 630 | 0.676243 | 0.867589 | 45 | 0 |
| DejaVu Sans Mono | 630 | 0.679149 | 0.952177 | 0 | 0 |
| Liberation Mono | 630 | 0.672818 | 0.964095 | 0 | 0 |
| Noto Sans Mono | 630 | 0.673121 | 0.943221 | 0 | 0 |

The 82 legacy exact-1 results disappear from the retained channel; the independent observed channel still reports 46 exact-1 pairs. This does **not** make any rejected alphabet acceptable. Source registration, path eligibility and polyline signatures changed; score reductions are not evidence of improved human discrimination. The large overlap between conventional and rejected-bank distributions also prevents interpreting one retained-score cutoff as a validated classifier. The observed channel and independent whole-shape/optical constraints remain necessary.

`registered_paths_matrices.npz` retains the complete pair matrices and availability masks. `registered_paths_validation.json` includes distributions, original lengths, per-scale states, path/frontier counts, exact font checks and timing. No candidate cap was used to finish these audits.

## 4. Nominal native search improved while sampling robustness worsened

The exact Phase104 continuation ran eight additional rounds. Every LP predicted essentially zero maximum violation, but all 24 line-search candidates failed exact acceptance. Two rounds improved through already measured fallback directions. Maximum positive residual fell **0.014925580 to 0.011339128**. This diagnoses unreliable local linear prediction; it does not prove constraint infeasibility.

`native_poll.py` adds dense direct polling over all 79 live continuous parameters. Every signed direction couples all four identities, and every trial recomputes the entire constraint set. Basis, cursor, generator state, step, counters and retained state are checkpointed. It is a bounded polling heuristic, not MADS or a convergence certificate.

Across **192 poll trials**, seven nominal transactions were accepted. All four coordinate blocks changed. Maximum nominal residual fell to **0.010599587**, with whole-ink and shared-path family violations still positive. Independent uncached evaluation reproduces the nominal result. The exact split/resume regression preserves parameters, residuals, basis, cursor, RNG, step, history and retained state.

The stronger rendering audit holds geometry fixed and changes only coverage integration and raster phase. It tests integration densities 4, 8 and 16 per raster-pixel axis at zero offset, plus six physical offsets at density 16. All 115 original constraints are evaluated at every condition. Maximum residual per named constraint forms a finite-condition envelope.

| Measure | Phase104 baseline | Phase105 nominal poll result |
| --- | ---: | ---: |
| Nominal maximum positive residual | 0.014925580 | 0.010599587 |
| Finite-condition maximum positive residual | 0.135791222 | 0.146802014 |
| Whole-ink family envelope | 0.036732567 | 0.046003793 |
| Shared-path pair 1/2 envelope | 0.102796092 | 0.102936282 |
| Shared-path family envelope | 0.135791222 | 0.146802014 |

All three failing envelope constraints worsen. The new candidate therefore **cannot replace the Phase104 comparison baseline** under this stronger check. The baseline itself remains infeasible. Nine sampled conditions are not a continuous robustness certificate.

`sampling_guard.py` compares complete evidence under an identical declared protocol, observer and policy. An independent review caught a concrete bypass in its first draft: deleting the same three failing constraints from both reports made the old comparison report acceptance and feasibility. The corrected guard requires all nine conditions, all policy-derived constraint keys, matching source hashes and consistent per-case witnesses. Its loader verifies actual checkpoint bytes, current observer sources and full signed residual matrices. Incomplete or incompatible reports cannot supply approval.

The candidate remains explicitly rejected. All **19 malformed-protocol/artifact cases** are rejected; a genuine reverse improvement is accepted, and an unchanged state is not counted as progress. The guard is an external experiment check; the nominal poll controller still optimizes its original nominal objective. There is no Phase104/105 production exporter or automatic alphabet promotion path, and saved outputs keep release qualification false.

Evidence: `solver_notes.md`, `native_poll/native_validation.json`, `native_poll_test.json`, `sampling/raster_stability.json`, `poll_sampling/raster_stability.json`, `sampling_guard_validation.json`, and `sampling_guard_tests.json`.

## 5. Group evidence needs a precise meaning

The historical family score maximizes each pair over blur scales before averaging within a group. The final nominal whole-ink and shared-path families exceed their 0.8 caps, while exhaustive same-scale triple scores stay below those caps. The selected pair witnesses need not occur under one shared viewing condition.

That distinction also exists at the path level. In the constructive fixture A contains X/Y, B contains X/Z, and C contains Y/Z. Every pair shares something, but the three pair winners cannot be one jointly registered motif. The pooled pair mean is about **0.707107**; the best coherent one-path-per-identity mean is **0.303690**.

A dense network of pair confusions remains a legitimate rejection reason. These examples distinguish that network from proof of one common structural cause. They do not justify weakening the old family constraints, especially when sampling stress independently exposes a failed pair. All historical caps remain unchanged.

Evidence: `path_counterexamples.md`, `native_witness_initial.json`, and `native_poll_witness.json`.

## 6. Remaining blocker and next implementation boundary

Original path extraction still starts from a thresholded raster skeleton. Registration preserves provenance once those graphs exist; it cannot make their birth stable. For unchanged native geometry, pair 1/3 retained scores at integration densities 4, 8 and 16 are **0.831059, 0.917459 and 0.816485**. All three winning witnesses occur at zero blur. Instability therefore precedes blur correspondence.

The next observer change must address representation stability and retain per-condition witnesses. The next solver must evaluate the declared condition envelope inside proposal acceptance rather than chase another nominal-only improvement. Changing family aggregation alone cannot repair the independently failing sampled pair.

Production requirements remain: nonredundant whole-set policy; free topology, graph growth and filled-region construction; 36 unfinished identities jointly built from empty geometry; independent optical and lexical audits; native/export agreement; and eventual evaluation of fully learned English reading. These four fixed-five-node fixtures and prior rejected alphabets must never become production seeds. No human fluency result is inferred from synthetic scores.

The academic-method comparison remains in `phase96/REPORT.md`. This correspondence procedure is a conservative geometric model, not a Bayesian common-cause observer. No new dependency or literature claim is needed for the causal implementation fixes documented here.

## Reproduction

Use the observed runtime in `phase104/environment.json` and pinned dependencies in `phase104/requirements.txt`. No new dependency was added. Run from archive root through `phase105/run.py`, which preserves failure status while emitting a single-line error. Individual scripts remain available for programmatic inspection.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py test_path_evidence.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py test_sampling_guard.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py sampling_guard.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py path_registration_review.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py test_path_pruning.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py audit_registered_paths.py --resume
```

The source archive includes all new code, saved counterexamples, full pair matrices, native checkpoints, numerical sampling arrays, independent review outputs and `phase105/JOURNAL.md`. All **119 Python files** from the Phase104 bundle remain byte-for-byte unchanged. No rejected candidate is labeled qualified.
