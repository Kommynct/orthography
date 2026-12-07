# Phase156: Benchmark overhaul, development execution complete

## Decision

Synthesis remains paused. Acceptance-v1 unchanged. The independent 1shot reserve remains untouched. Separate measured human behavior, the observer predicting it, and the geometry optimizer. The new evaluator is a stricter development instrument, not an admitted universal benchmark. No tested model consistently outperforms comparators on unseen artificial-script responses. No claim of world-best performance or perfect validity.

## Implementation and reproducibility

- `PROTOCOL.md` and initial `SOURCES.md` committed before execution at `1e564678a447a70025dc25d6508c492a678b3c27`. Follow-up public source checks appended. No new human dataset or geometry generated. Original Phase155 source archives and frozen prediction/result hashes verified; reproduced all six frozen conditional wrong NLL/rank scores within 1e-10.
- `metrics.py`: strict probability validation, directionality, conditional wrong-identity log loss/Brier, full correctness event and loss chain rule, macro/micro/worst target, tie-aware top-k and rank, observed highest-confusion rivals and underprediction, reader bootstrap, empirical and response-bias reader split references, held-reader tail retrieval. Empty, missing or impossible cases are not passing cases.
- `trials.py`: variable legal response sets, other/abstention and exact/conditional response scoring; finite joint sequence response spaces, exact and positional error counts. Not a complete implementation of arbitrary insertion/deletion alignment.
- `partition.py`: fail-closed held source/family/stimulus lineage/reader/exposure checks. `registry.json` records source provenance and missing tracks. Unit fixtures are synthetic scoring tests only.
- `compare.py`: actual-cell 48x48 optical/raw, CSF Fourier, shape-context assignment, low-order moments, frozen elastic and stress rankings; conditional nonnegative Luce distance readouts learned from wrong responses on the other source. CSF and moments are transparent inspired comparators, not exact original published systems or historically calibrated retinal geometry. 100 reader-disjoint two-way reference splits; 2000 paired reader bootstrap draws.
- `calibrated.py`: extension after initial development scores were seen, four ridge values [.001,.01,.1,1] selected by disjoint-reader calibration exclusively within training source, then refit on all training-source readers. Keep paired G/H and Sloan conditions together, no target-source fit. Report all methods, no post-hoc winner. These results remain retrospective, not newly independent validation.
- `sequence_audit.py`: extension after initial development, exact original CVC responses and legal 512-word space plus NO_RESPONSE and OTHER. Same 24 readers across G/H (not 48 independent readers), verified by IDs. Opposite-script, disjoint-reader train/test folds, combined over disjoint held halves. Joint empirical position-error-pattern reference preserves each factorized comparator's marginal error probabilities; conditional rival distribution unchanged. Separate label-only reference to expose phonetic/production confounds, not a causal estimate.
- Tests passed: metrics, trial/sequence, partition fixtures. Initial sequence assertion about reader provenance was corrected after actual source inspection. The final runs completed successfully. Earlier Phase155 and Phase153 dependencies are frozen, not modified.

Runtime: Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, scikit-image 0.26.0, Pillow 12.3.0, pandas 2.2.3, Numba 0.65.1, preinstalled. From extracted phase archives in repo root; source archives in PATH_TO_INPUTS, Phase155 `out/` present:

```sh
python -m phase156.test_metrics
python -m phase156.test_trials
python -m phase156.partition
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m phase156.compare PATH_TO_INPUTS phase156/out
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m phase156.sequence_audit PATH_TO_INPUTS phase156/out
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m phase156.calibrated PATH_TO_INPUTS phase156/out
```

Results, exact commands' outputs and manifest SHA256SUMS supplied in evidence archive. `out/geometry.json`, `readout_fits.json`, `results.json`, `nested_fits.json`, `nested_results.json`, `sequence.json`. No participant-level records redistributed.

## Findings: wrong-rival prediction

Each line is a separate condition. Rank chance .5; lower NLL better; lower worst-target rank indicates concealed hard targets. Nested combined comparator is one prespecified comparison, not selected as winner on evaluation source.

| Condition | Frozen micro rank | Frozen macro rank | Frozen worst target | Frozen wrong NLL | Uniform NLL | Nested combined wrong NLL |
|---|---:|---:|---:|---:|---:|---:|
| Sloan 5deg | .5973 | .5924 | .3657 | 2.8233 | 2.0794 | 2.0618 |
| Sloan 10deg | .6112 | .5997 | .3532 | 2.7889 | 2.0794 | 2.0606 |
| G consonants | .5064 | .5042 | .4620 | 2.0734 | 1.9459 | 1.9870 |
| G vowels | .4659 | .4590 | .4172 | 2.4672 | 1.9459 | 1.9965 |
| H consonants | .5024 | .4977 | .4165 | 2.3226 | 1.9459 | 1.9913 |
| H vowels | .4845 | .4958 | .3342 | 2.4953 | 1.9459 | 2.0313 |

Direct calibration greatly reduces overconfidence but combined model still loses to uniform for all four unseen artificial-script conditions. Some individual comparators show isolated improvements (raw H vowels NLL 1.9366, rank .5605), no consistent advantage. Within-family held-reader response-bias-only rank for Sloan5/10 is .6315/.6256, beating frozen model; per-target empirical reference .6557/.6616. Neither is a source-held model, and empirical repeatability is not a theoretical ceiling. Sloan S->R at 5deg: observed 194, conditional predicted count 18.59. See full directional table and reader uncertainty, not just overall score. The conditional optical and geometry models are approximate; all behavioral sources have already been examined in previous phases.

## Findings: accuracy and sequence dependence

Frozen full-response softmax/lapse on valid alternatives predicts .9798/.9800 Sloan5/10 correct versus observed .7077/.6852. Predicted artificial role accuracy .9969-.9992 vs .8404-.8974 observed. This is a falsification of the predictor applied as a full choice distribution, not a physically calibrated prediction at original display conditions.

G valid CVC 18,842, exact 14,777, triple error 940; H 18,818, exact 15,196, triple error 825. Frozen independent positional model predicts virtually zero triple errors in both. Opposite-script, reader-disjoint empirical joint pattern comparator (not a visual observer) versus factorized optical model:

| Script | Full NLL factorized | Full NLL joint | Triple errors observed | Factorized expected | Joint expected |
|---|---:|---:|---:|---:|---:|
| G | 2.05454 | 1.83772 | 940 | 28.79 | 826.81 |
| H | 1.90706 | 1.70363 | 825 | 39.37 | 942.65 |

Preserved marginal error probabilities; joint events add predictive signal. Cross-script label-only vowel rank .578/.582 with different held readers suggests possible shared phonological confounding; does not isolate visual similarity. Full task includes NO_RESPONSE/OTHER (G 1125, H 1150); G one missing response excluded. Frozen valid-CVC NLL has different coverage and cannot be directly compared with full-response comparator NLL.

## Next requirement

Secure independent, geometry-linked actual human multi-choice visual identity evidence on wholly unseen learned/novel glyph families, including directional tails and mixed digits; existing sources cannot qualify the observer. Public search identified useful benchmarks and methods but not a verified adequate primary dataset. Reserve binary category transfer is a separate endpoint; do not spend it as a substitute. Add strongest verified learned visual baselines on matching task, test independent observer generalization, and only then consider resuming geometry synthesis. Full contextual insertion/deletion, calibrated perturbation, numeric-only/mixed-digit, four-style and learned reading tracks still missing. No new admission, no paid compute, no synthesis, no claim of superiority or perfection.
