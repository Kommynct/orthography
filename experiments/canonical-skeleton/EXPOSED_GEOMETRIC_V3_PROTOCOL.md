# Exposed development protocol: visual-set attraction v3 (NONQUALIFYING)

Implemented **before** seeing v3 evaluation numbers in public CI. Existing human Collins matrices have already been exposed and influenced model selection; this is a development comparison, **not** preregistered independent validation. No synthesis or acceptance-gate changes.

## Mechanism to test

A global, stimulus-independent choice attraction can arise from the offered set itself: symbols visually similar to many other offered options may be selected more frequently when the observer makes an error. Estimate the attraction of each offered shape from **only** geometric distances: log mean of exp(-distance) to others, standardized across the complete offered set. Multiply choice weights by exp(weight × attraction). All shape identities are exchangeable; no letter-specific parameters, no fitted target→response tables. This is related to Luce's biased-choice framework, but the premise that *geometric attraction explains response bias* remains a hypothesis. [Mueller & Weidemann (2012)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3271710/) motivate separating similarity, sensitivity and bias.

## Frozen comparison on Collins

- Same 11 readers, nine radial shapes, 160 presentations/target/reader, exposed 2024 dissertation counts.
- For each held-out reader, v2 parameters fit on ten other readers using existing `factorized_collins_dev.py`. Holding those fixed, fit exactly **one** signed attraction weight [-4,+4] on **incorrect** choices of the ten training readers. Do not use the held-out reader for any calibration.
- Original v2 and original v1-with-response-prior are unchanged baseline comparators. The v1 prior is trained from readers of **the same offered family** and **cannot** transfer to unseen glyph identities.
- Evaluate full-choice and conditional wrong NLL, reader-bootstrap paired NLL intervals (2,500 resamples), Brier score, absolute-error MAE, directed top-ten recall and coverage, asymmetry sign agreement/MAE and largest observed asymmetric pair.
- **Advance criterion for further exposed development, not qualification:** v3 improves both NLLs over v2 with upper 95% whole-reader bootstrap delta <0 and does not degrade Brier, wrong-error MAE, directed worst-pair coverage or asymmetry agreement. If any criterion fails, report the failure. Regardless of outcome, no observer admission is possible from Collins.

## Known limitations

Original Collins display pixels absent and all source families exposed. Parameters may encode exposed shape-family artifacts; no independent family can be scored after seeing its outcomes. V3 models neither retinal pixel size and contrast nor reader-specific response criterion. No new responder records were acquired. All test fixtures are synthetic, never human witnesses.

The v1 frozen `geometry_observer.py`, `INDEPENDENT_PRESCORE_V1.json`, Phase186 `acceptance-v1`, protected reserves and accepted glyphs remain untouched.
