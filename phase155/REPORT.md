# Phase155 — frozen human wrong-rival prediction test

## Decision
FAIL for unseen-family rival prediction. Synthesis remains paused by user instruction. No alphabet generation, architecture search for synthesis, admission, qualification, acceptance-v1 change, new acquisition, or 1shot reserve access.

## Protocol
See PROTOCOL.md and FROZEN.md, committed before outcome scoring. Frozen Phase153 elastic_only fit; no test-label fitting, readout calibration or post-hoc model selection. Both evaluation sources are disjoint from the fitted recognition model's training source, but their outcomes were examined in earlier research phases; this is frozen transfer, not a newly blinded human experiment.

Sloan: original 196 MAT files and eleven pinned PNGs; 49 readers, 27,440 fixation-valid central reports, 2,666 excluded, nine response alternatives DHKNORSVZ, 13,720 valid per eccentricity. Actual flankers unavailable; original runtime and exact stimulus angular rendering are not established.
Rastle rtx5j Exp2: original 384 word images, 1,536 cells extracted by prior Phase124 procedure, 40 median prototypes including four silent markers per artificial script; 24 readers each. G: 19,968 records, 18,842 valid CVC, 1 missing, 743 no response, 382 other. H: 19,968 records, 18,818 valid CVC, 545 no response, 605 other. Score valid aligned CVC substitutions within the eight legal alternatives per role. These are phonetic-code labels, not the appearance of Latin glyphs. Read-aloud confusions include possible lexical, phonological, positional, and production effects. They do not isolate visual similarity.

Score off-diagonal actual wrong-rival ranks, capture, Spearman, normalized conditional wrong-label NLL, simple optical comparison, reader bootstrap and empirical reader split-half references. Rank percentile chance .5; best 1. Correct responses excluded. Two-times nominal 24-unit cell; actual-cell and registered max span20. Native area resampling, Gaussian .55 optical baseline; coarse localized fade/blur probes with radius5 on raster boundaries, as in Phase153 policy. Actual/registered probe totals Sloan 452/390, G 282/472, H 338/412. Conditional wrong probabilities derive from intact frozen scores (softmax/lapse then renormalization); stress scores used for rank, not as calibrated probabilities. Split-half is empirical repeatability, not a theoretical upper bound.

## Results (actual-cell intact primary)

| Condition | Wrong reports | Frozen rank | Reader bootstrap interval | Optical rank | Human split-half | Top1 | Top3 | Conditional NLL | Uniform NLL |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| Sloan 5deg | 4010 | .5973 | [.5846,.6100] | .5887 | .6559 | .1848 | .5127 | 2.8233 | 2.0794 |
| Sloan 10deg | 4319 | .6112 | [.5995,.6225] | .5898 | .6609 | .1982 | .5325 | 2.7889 | 2.0794 |
| G consonants | 4042 | .5064 | [.4901,.5330] | .5294 | .5770 | .1435 | .4127 | 2.0734 | 1.9459 |
| G vowels | 3007 | .4659 | [.4282,.5156] | .5031 | .5831 | .1254 | .4041 | 2.4672 | 1.9459 |
| H consonants | 3862 | .5024 | [.4813,.5306] | .5375 | .5768 | .1491 | .4213 | 2.3226 | 1.9459 |
| H vowels | 2420 | .4845 | [.4440,.5223] | .5350 | .6110 | .1244 | .4417 | 2.4953 | 1.9459 |

Actual-cell stress ranks in same order .6123,.6203,.4958,.4771,.5155,.4780; optical stress .5897,.5866,.5292,.5053,.5193,.5344. Registered intact .5954,.6085,.4991,.4567,.5072,.4896; registered stress .5942,.6045,.5122,.4805,.5138,.4896. No rescue of artificial-script transfer. Sloan S→R: 194/173 actual wrong reports, rank seven of eight at both eccentricities. G p→b: 114 reports, last of seven rivals; G b→p: 130, sixth. G vowel A→i: 92, last. H v→z: 120, last; H vowel 5→Q:142, last. These artificial labels are phonetic codes.

Familiar-letter rank has signal but modest advantage over optics; top-three retrieval can be worse. All four artificial-script strata approximately chance with intervals including .5 and below empirical split-half. Conditional wrong NLL worse than uniform in all six. Thus the benchmark is inadequate for synthesis; not proof that human visual geometry contains no transferable signal. No claim of prospective task-isolated visual recognition. Diagnose specific rival failures, distinguish speech/lexical effects, freeze and validate an improved model on whole unseen visual glyph families with actual wrong choices, before any further generation. Existing evidence first; do not expend independent binary categorization reserve to obtain an easier positive result.

## Reproduction
Extract evidence.tar.xz at repo root alongside prior source dependencies and original pinned source archives.
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m phase155.evaluate predict /mnt/data/files phase155/out
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m phase155.evaluate evaluate /mnt/data/files phase155/out
```
Python 3.13.5, numpy 2.3.5, scipy 1.17.0, scikit-image 0.26.0, Pillow 12.3.0, numba 0.65.1, pandas 2.2.3.
SHA256 executed evaluate.py: 032c7acbd6a62d5ca204506fd6a996c6005ddb3f14b7d0d426531bbaeb990515
Predictions: 3af7d2f381dfa60f5289473f13cf0d860d75c3b3ad86b4143bede2226ab87f16 (219878 bytes).
Results: da0b5fb2190b7d996fdaf662b8af5f1507c3a0a456632d63949f88fd4bf71176 (317032 bytes).
Evidence archive SHA256: 97320775ec0b585fe3d106db900f9fc7a446a069b30e307fa0ea6bde3c627f7c (70108 bytes; exact code, frozen predictions, full aggregate results and per-pair matrices; no individual subject data).
