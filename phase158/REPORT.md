# Phase158 — recovered nonverbal category choices

Protocol frozen 013f6da128e4af8b79c8e76dbccafe1bc183b696, geometry amendment 21f07d9da0c86224719df75966e93c0917155e51 before scoring. Existing Tiedemann source SHA256 verified; no new acquisition. No 1shot reserve access, synthesis, or acceptance-v1 change.

Recovered Experiment 3 opaque MATLAB table data via a narrow pinned-schema workspace decoder. Fifteen response tables, 320 rows each, all response names, trial numbers, target labels, numeric code mappings and correctness flags verified. Two stimulus index tables agree by name; standalone numeric index array is a permutation, not equal order. Direct filename linkage to the archived original JPEG outlines avoids ambiguous within-category index convention. Fixed 128 threshold, closed-outline fill, at most three binary-closing iterations, longest bounding side 80 px, area downsample and vertical reversal into 96px cell. All 8 exemplar BMPs correctly identify their corresponding rasterized source contour as nearest, MSE range .00133–.01870. One of 320 queries could not be filled reliably and was excluded before scoring; 319 × 15 = 4785 evaluated judgments, 689 wrong original-category choices. Original category is an experimental reference, not objective correctness for ambiguous variants. Filled silhouette approximation differs from actual line presentation; not calibrated retinal geometry.

## Results

Frozen Phase153 elastic-only model, original weights and 4x scale, versus Exp6-only native pixel fit and uniform. Full response NLL and conditional wrong-choice NLL in nats; rank higher is better. All numeric predictions generated and hashed before loading Exp3 judgments beyond initial schema sample.

| Split | Model | Full NLL | Wrong NLL | Wrong rank | Top-1 | Top-3 | Worst-target rank |
|---|---|---:|---:|---:|---:|---:|---:|
| all | elastic_frozen | 0.9191 | 1.4186 | 0.7932 | 0.4354 | 0.8403 | 0.7161 |
| all | native_exp6_fit | 1.6909 | 2.0035 | 0.6280 | 0.3135 | 0.5515 | 0.5242 |
| all | uniform | 2.0794 | 1.9459 | 0.5000 | 0.1429 | 0.4286 | 0.5000 |
| dev_family | elastic_frozen | 1.0017 | 1.5227 | 0.7819 | 0.3670 | 0.8378 | 0.7161 |
| dev_family | native_exp6_fit | 1.6269 | 2.1026 | 0.6547 | 0.3032 | 0.5957 | 0.5476 |
| dev_family | uniform | 2.0794 | 1.9459 | 0.5000 | 0.1429 | 0.4286 | 0.5000 |
| cal_family | elastic_frozen | 0.7271 | 1.2476 | 0.8388 | 0.5263 | 0.8882 | 0.7879 |
| cal_family | native_exp6_fit | 1.5279 | 1.9399 | 0.5614 | 0.2829 | 0.5000 | 0.5242 |
| cal_family | uniform | 2.0794 | 1.9459 | 0.5000 | 0.1429 | 0.4286 | 0.5000 |
| held_family | elastic_frozen | 0.9470 | 1.3370 | 0.7764 | 0.5093 | 0.8012 | 0.7337 |
| held_family | native_exp6_fit | 1.9809 | 1.8321 | 0.6284 | 0.3665 | 0.4969 | 0.5859 |
| held_family | uniform | 2.0794 | 1.9459 | 0.5000 | 0.1429 | 0.4286 | 0.5000 |
| unlisted_as_swap_base | elastic_frozen | 1.0973 | 1.3433 | 0.8089 | 0.4711 | 0.8388 | 0.7197 |
| unlisted_as_swap_base | native_exp6_fit | 1.8261 | 1.9430 | 0.6753 | 0.3678 | 0.6095 | 0.5455 |
| unlisted_as_swap_base | uniform | 2.0794 | 1.9459 | 0.5000 | 0.1429 | 0.4286 | 0.5000 |
| held_unlisted_as_swap_base | elastic_frozen | 1.0192 | 1.1699 | 0.8121 | 0.6373 | 0.7647 | 0.7795 |
| held_unlisted_as_swap_base | native_exp6_fit | 1.9243 | 1.5368 | 0.7500 | 0.5490 | 0.6569 | 0.6949 |
| held_unlisted_as_swap_base | uniform | 2.0794 | 1.9459 | 0.5000 | 0.1429 | 0.4286 | 0.5000 |

Paired 2000 reader bootstrap, conditional on the source and items: elastic minus native wrong-rank gain all [.14652,.18642], held-target [.10865,.18581], held-target/unlisted base indicator [.02592,.10035]. Wrong-NLL difference corresponding [-.66429,-.50653], [-.58869,-.40393], [-.46192,-.28381]. These are not independent-family confidence intervals. Observed correct-origin-category fraction .8560, elastic predicted .5274; substantial underconfidence despite better conditional wrong predictions. Worst directional pair jagged→protrusion 82 actual, 22.32 predicted conditional on observed wrong-query set. Calibration/tail errors remain serious. Results not proof of human reading fluency or new source transfer. Held target classes 4 and 8 excluded from fitted origin/donor training and calibration pairs but exemplars present among eight alternatives. Same source and families as Exp6, possible reader overlap, shared shape ancestry. 165/320 conservatively flagged as matching a listed Exp6 base under either plausible index convention; this is a sensitivity indicator, not certified lineage independence. Remaining held subset 33 items, 495 judgments, 102 wrong choices. Independent primary visual identity evidence remains essential. Generation stays paused. No pretrained representations or variability learning evaluated this phase.

## Reproduction

Unpack earlier Phase153 code archive and Phase156 benchmark code first. From repo/work root:

```sh
for start in 0 64 128 192 256; do OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m phase158.batches /path/One_shot_drawing_task.zip phase158/batches "$start" "$((start+64))"; done
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m phase158.audit /path/One_shot_drawing_task.zip phase158/out
```

Use Python 3.13, SciPy 1.17.0 and existing NumPy/Pillow/Numba/skimage runtime. Narrow decoder uses private SciPy MAT5 parser; unsupported layout fails closed. Monolithic execution timed out; same predictions completed in bounded batches. Archived exact scripts, frozen predictions, aggregate results. No individual responses or original images included. Keep separate from independent reserve. Next: investigate stronger learned visual representations and calibrate observer on permissible development data; new source independent direct visual wrong-identity test required before synthesis. Do not tune to Exp3 held judgments and claim independent confirmation.
