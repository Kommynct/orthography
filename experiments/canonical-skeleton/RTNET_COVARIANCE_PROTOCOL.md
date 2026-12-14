# Phase192 — exemplar covariance as conditional rival evidence (RTNet development)

**Frozen before execution.** Starting commit a53e485364de850a45a565e3b1ac4b311f6c016d. No independent qualification, no glyph synthesis. Phase191 verified replay 49206949408, 28/28 tests, 19 adapters; archive a53e485364de850a45a565e3b1ac4b311f6c016d. Scalar correction of fixed aggregate rivals is insufficient. New hypothesis: anisotropic, class-conditional variability of visual exemplars constrains *which* rivals are plausible, independently of the population response gain. Prior isotropic-noise exemplar density was a finite mixture; here each class is moment-matched to a continuous Gaussian, so within-class covariance is an explicit uncertainty model. It is not claimed to be biologically calibrated or superior in advance.

## Inputs and boundary

Reuse exact previously exposed RTNet source, 480 stored fields, 60-reader primary and 57-reader sensitivity (overlapping, not independent), 25 crossed reader/base folds. Same public files and SHA256 as original density result `results/rtnet-density/rtnet-density-20261211-01/results.json`, Git blob a2298b1469c35ddfcd61fd91bad9579ce54a96a2, SHA256 1257d1e33fb8d57fdfc2bee4eea5a0161ac43364c0a11313591857bbf3dcd78b, ledger A96. No new source search. Exact known source retrieval is necessary because archived pair aggregates cannot recover image evidence. Source geometry and inclusion limitations unchanged. Verify original source manifest, both exposure ledgers and all source hashes; original MNIST TRAIN only, exactly the same balanced 9600 exemplars (1200 per class, seed 186202), verified training image and label SHA256. No clean TEST download, matched exemplar, query identity in predictor, new outcome source, former Sablé HOLD, German, protected outcomes, reserves or candidate access. Source-only visual evidence computed before decoding actual RTNet choices; use source target IDs only in existing design linkage, stimulus-labelled baseline cross-fit and evaluation.

## Locked visual mechanism

Use same pooled 14×14 registered field, exterior pooled noise SD, headroom and gain/translation nuisance assumptions as original RTNet density. For each five fixed integer translations of clean 28×28 training bank, calculate class means and population covariance using only original training pixels/labels; eigendecompose covariance (PSD up to numerical roundoff). Conditional on gain g in {.5,1,1.5}, observed recovered query q has Gaussian mean g*mu and covariance g²*C+v*I with v from same exterior noise estimate. Compute Mahalanobis term AND log determinant; common -d/2 log(2π) omitted. Equal normalized mixture over 15 states via logsumexp. No shrinkage or free shape parameters, positive noise floor. This is an approximate stored-space likelihood, not certified human sensory variance. Compare:

- class-specific full covariance (fixed lead);
- pooled within-class full covariance shared by all options;
- class-specific isotropic covariance preserving class trace (orientation ablation);
- pooled isotropic covariance;
- mismatched covariance (cyclic permutation of class covariance, fixed mean retained; non-outcome-dependent negative);
- original deformation and density models, exact previous code and inputs, no changes to original archives.

All new models use original factorial gain/lapse/response-bias readout fit on training-only reader/base intersections. Include unmodified class-covariance evidence with original no-bias readout as an ablation; no additional learned pair constants or target-conditioned parameter. Use original evaluator without changing original code. Old lead remains separately documented. Check replay parity against original density result for all reused controls, same exact observation counts, NLL/Brier, severe recall and directed pair risk, tolerance 1e-7 (floats), no acceptance on parity failure. Record all models and both cohorts.

## Original criteria retained

Fixed lead `cov_class_bias/factorial`. Require strict full AND conditional wrong NLL improvement, nonworse Brier, severe top10 recall, worst observed pair absolute error, max directed pair absolute error vs original deformation, deformation+bias, multiscale ridge/centroid, both original biased density controls, and all four covariance controls in **both** cohorts; wrong NLL below log(7). No pooled acceptance or post-hoc lead replacement. Original evaluator preserves four conditions, paired reader/base/crossed bootstrap against deformation (1000 draws), response and error calibration, repeat, directional asymmetry, complete choice rows. New lead criteria are a conjunctive development comparison, not new acceptance-v1. No biological, family-transfer or independent claim. Negative even if likelihood improves while severe rivals fail. No exposed-fold parameter sweep. If fails, preserve and do not retry model variations on these outcomes.

## Execution

Fresh explicit request, pinned parent and exact allowed file delta, public CPU GitHub Actions; original lock and original source adapters. Regression tests verify analytic Gaussian score, mixture normalization, PSD and noise behavior, covariance orientation and permutation invariants; reuse original tests. Archive full aggregate results, report, source hashes. No raw reader IDs, choices, pixel payloads, clean-test or candidate artifacts committed. No automatic retry. Any source/test/parity failure closes the run without scientific inference.

## Execution-only replay repair

First run [49207537696](https://github.com/Kommynct/orthography/actions/runs/49207537696), 40/40 tests, terminated before archiving because independently refit fine-density biased control differed on conditional wrong NLL. Exact discrepancy not emitted; do not attribute to a particular numerical cause without evidence. No scientific result from that run.

Freeze the historical control readout coefficients, scales, and 25 reader/base fold identities from the pinned original aggregate archive, rather than numerically refitting them. Reconstruct their probabilities with original predictors, original source and geometry, same folds and denominators, check training counts and readout schemas, unchanged 1e-7 parity tolerance on both cohorts and all conditions. Only after both control replays pass may the unchanged new-model fits run. If numerical drift remains, archive exact failing metrics and pair risks, no new-model fit or human-score comparison, mark execution failure. Original models, data, criteria, and scientific protocol unchanged. This is a fresh explicit repair request, not an automatic retry.
