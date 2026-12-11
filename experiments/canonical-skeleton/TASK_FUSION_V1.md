# Task-aware evidence fusion v1 — exposed-only protocol

No independent human witness, no acceptance, no synthesis. Preserve Collins v3 failure. Freeze legacy geometry observer, prescore, accepted glyphs, reserves and fixtures.

## Evidence-to-parameter mapping

| Source | Actual measurement | Development use | Missing evidence |
|---|---|---|---|
| Collins 2024 (11 readers; nine options) | Per-reader directed wrong-identity choices, omissions | Nine-way likelihood, error risk, conditional rival selection | Original stimulus pixels, retinal viewing scale, new source family |
| Sable-Meyer exposed Phase160/164 (50 DEV readers; six options) | Per-reader delayed-match chosen identity; 65/3400 errors | Six-way likelihood, source-specific risk, conditional rivals | New family, learned isolated glyph reading; 75 HOLD readers are PROTECTED |
| Auckland | Original vectors and rounded aggregate group proportions | Source-only geometry sensitivity, not fitted | Individual opportunity counts, exact deployed pixels |
| Pelli 2006 | Original Yung font, published thresholds | Geometry and threshold diagnostics only, not fitted | Raw directed human choice records and task display parity |
| Morgenstern/Pfaff/McCarter | Binary classification or presence | Binary accuracy only with a justified task link; no fit | Selected wrong identity |
| Omniglot | Unfamiliar original source glyphs | Geometry only, no human fit | Verified raw per-person chosen identities |
| German 2023 | Source images and array headers | No human outcome use; SEALED | Source family independence, deployed scale, outcome-blind exemplar prescore |
| Historical Phase124/120/181/164 | Task-specific prior exposed results | Existing diagnostics preserved, no refit or double counting | Independent unseen-family wrong glyph certification |

## Test preregistration

One shared latent geometric **rival-distance** factor is the smallest testable bridge. Task-specific absolute error intercept and slope are *not* shared. Wrong-rival conditional softmax is normalized over the actually offered wrong choices, never a fictional confusion matrix.

Five reader-held-out folds per source. Compare separately fitted temperatures, one pooled temperature, two partially pooled temperatures with prespecified sensitivity penalties sigma=1 and sigma=4, a uniform-rival negative control, and a deterministic geometry permutation negative control. Report full-choice NLL, conditional wrong-choice NLL, Brier, reader wrong rate MAE, directed pair L1, worst pair support and fitted coefficients separately by source. No cross-task scalar aggregate. A prior scale selected in hindsight is not an identified population hyperprior.

Each Sable read is restricted to Phase160 previously exposed DEV manifest, individually verified by source Git blob hash; the 75 protected HOLD files are never fetched. Collins count CSV SHA256 is pinned. Legacy protected reserve files and all German human arrays are excluded from code paths.

## Identifiability

Binary correctness yields a scalar q=P(correct), but each of K-1 wrong rival probabilities has marginal sharp interval [0,1-q], with total wrong mass 1-q. A pairwise discrimination response cannot determine a larger choice-set probability without task invariance/independence assumptions. Contrast thresholds and reaction times do not identify wrong identities without independently validated links. Here beta and pixel-distance scaling are confounded; any observed agreement on beta may reflect the two tasks' source-specific normalizations, not shared physiology.

Collins approximate raster and Sable delayed matching (target shown at choice, two-second delay) differ. Conditional wrong-choice temperature is a testable statistical hypothesis, not a certified common perceptual law. Within-source reader splitting cannot imply source-family-independent prediction.
