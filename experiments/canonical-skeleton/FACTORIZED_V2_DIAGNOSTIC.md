# Factorized observer v2 — EXPOSED MODEL-ONLY DIAGNOSTIC

**Status: uncalibrated experiment, not evidence of human prediction.** Auckland is exposed; no human outcomes were used, no novel qualification attempted.

## Mechanism diagnosis
The frozen v1 choice model uses `(1-lapse) softmax(-beta * distance) + lapse/n`, with beta=9.6, lapse=0.4 from the Collins grid boundary. On Auckland symbols, relative correct-vs-rival scores suppress the non-lapse error channel, leaving 99.04–99.81% uniform predicted wrong mass and max wrong rival share only 11.49% (128px). This is a *structural coupling* of errors to uniform guesses.

The separate `factorized_observer_v2.py` predicts binary absolute error via a closest-rival logistic hazard, then distributes errors among rival identities via a diagonal-excluded geometric softmax. `wrong_guess` only dilutes **conditional** rival choice, not absolute error rate. This is a **candidate architecture**, not a fitted observer. No hidden letter-specific branches. Symmetric geometric distances can still produce directional wrong-choice probabilities due to target-dependent denominators and error hazards, but observed decision biases and reader variability remain unmodeled.

## Illustrative source-only sensitivity, not fitted to Auckland human outcomes

Distances are existing frozen source-only Auckland matrices; no source artwork redistributed. Demonstration parameters: error intercept=0, error slope=2, wrong_guess=.02 (arbitrary illustrative values, **not proposed calibrated parameters**). Rival temperature varied explicitly; no numerical configuration is certified. All shares conditional on an incorrect selection.

| Render px | Rival temperature | Largest wrong rival share | Mean normalized wrong entropy | Mean absolute error hypothesis |
|---:|---:|---:|---:|---:|
| 64 | 2 | 0.2472 | 0.9594 | 0.2213 |
| 64 | 6 | 0.6134 | 0.7249 | 0.2213 |
| 64 | 12 | 0.9097 | 0.4338 | 0.2213 |
| 128 | 2 | 0.2401 | 0.9647 | 0.2043 |
| 128 | 6 | 0.5797 | 0.7550 | 0.2043 |
| 128 | 12 | 0.8784 | 0.4706 | 0.2043 |
| 256 | 2 | 0.2315 | 0.9685 | 0.1986 |
| 256 | 6 | 0.5573 | 0.7744 | 0.1986 |
| 256 | 12 | 0.8651 | 0.4938 | 0.1986 |

Frozen v1 at 128px: maximum wrong rival share 0.114928; wrong-choice normalized entropy at least 0.999948. The new architecture **can represent** meaningful wrong-rival concentration while changing absolute error independently. This demonstrates expressivity, **not** accuracy, likelihood improvement, calibrated transfer, or successful independent validation.

## Remaining failures and safeguards
- No identifiable absolute-error hazard, temperature or wrong-guess calibration across source families; Collins beta/lapse should **not** be copied into v2.
- Nearest-distance risk depends on offered set and physical viewing size; current median normalization and raster blur still lack retinal scale invariance.
- No response popularity, response asymmetry learned independently, reader-level heterogeneity, crowding or fluent reading model.
- Auckland displayed trial pixels and reader-level human counts unresolved. The existing published rounded pooled matrix is exposed and cannot be recast as independent scoring.
- Do not replace frozen v1 or modify `INDEPENDENT_PRESCORE_V1.json`; a new prescore freeze must include v2 source hash, calibrated parameters and prior committed outcome-blind predictions. No qualification until actual independent target-to-chosen responses are acquired.
