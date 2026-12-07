# Phase163 — correspondence binding correction, retrospective human diagnostic

Protocol and structural implementation frozen before scoring in ff84bbd083f2c21b6cc401554e6fcc9303253cf9. No new fit, source acquisition, 75 former HOLD re-scoring, 1shot_2020 reserve access, synthesis, gate change or negative fixture modification. Prior Phase162 outcomes are exposed; all claims here development only.

## Mechanism

Original Phase153 correspondence chooses a cyclic ordered partial match for each ring pair, then independently assigns rings at each contrast level. Intrinsic shape credits do not encode inter-component location. Phase161/162 shared-frame variance after assignment changed no ranks. Phase163 moves common spatial gating and cross-level shape-context affinity into the local weight matrix before cyclic DP/exclusive ring assignment. Spatial kernel same .04 scale in normalized units, intensity-weighted whole-shape centroid, no arbitrary rotation/scale. Context is signed radial/angular density pooled across all levels with continuous length/contrast mass; Bhattacharyya overlap, no fit. Cross-level descriptors share evidence; assignments still independently capacity-limited at each level; not full persistent part ownership. Original replay and coefficients preserved. Isolated no-rarity/no-relative ablations retain exactly other frozen terms.

All ten deterministic fixtures passed identity and exclusive bounded-credit checks. Original structural credit loss on disconnected component relocation and exchange effectively zero (-3.8e-15/-1.2e-15). Spatial/context/joint losses respectively 2.763/1.795/3.789 relocated, 4.665/3.157/5.751 exchanged. Moving counter loss original .000766, spatial .378065, context .057112, joint .432497. Whole-shape integer translation gives zero structural gated loss (native term remains position sensitive). Small component fade original 1.820923, spatial 2.189879, context 2.038532, joint 2.400310; stronger structural loss is not evidence of human damage robustness, requires uncertainty. These are deterministic witnesses, not human labels. Exact matrices in fixtures.json (blob b63a64073f0ba3b91368226d60771931de76c3f1).

## Human DEV on same 50 exposed readers

All five batches exactly reproduce Phase161 3400 valid/65 wrong, all trial pair counts, old baseline wrong rank/NLL and pair L1. Same 68 canonical PNGs, rendering, six offers, paired 2000 reader bootstrap. Conditional fixed-rank probability diagnostic, no full event inference. Original aggregate commit 08dd3a4b11a29a91dc2ca8445b3679b22284108e, blob 15505f43cf378129985e23748075e1015f90baaf. Separate aggregate tie audit (same 1e-12 roundoff treatment as Phase162; per-trial scores unchanged), opportunity-adjusted ranks based on actual error offers, not absolute pair probabilities.

| Model | Wrong rank | Wrong NLL | Top1 | Macro | Worst | Count tail (tie audit) | Opportunity tail >=2 (tie audit) |
|---|---:|---:|---:|---:|---:|---:|---:|
| elastic_replay | 0.903846 | 0.836530 | 0.769231 | 0.796338 | 0.250000 | 0.807468 | 0.946970 |
| credit_only | 0.923077 | 0.759607 | 0.830769 | 0.818939 | 0.250000 | 0.827922 | 0.977273 |
| no_rarity | 0.919231 | 0.774991 | 0.830769 | 0.817803 | 0.250000 | 0.827922 | 0.977273 |
| no_relative | 0.903846 | 0.836530 | 0.769231 | 0.796338 | 0.250000 | 0.807468 | 0.946970 |
| spatial_credit | 0.923077 | 0.759607 | 0.800000 | 0.840530 | 0.250000 | 0.855519 | 0.977273 |
| context_credit | 0.915385 | 0.790376 | 0.815385 | 0.801894 | 0.000000 | 0.811688 | 0.977273 |
| joint_credit | 0.911538 | 0.805761 | 0.784615 | 0.806439 | 0.250000 | 0.821429 | 0.977273 |
| dinov3_base_layer13 | 0.915385 | 0.790376 | 0.800000 | 0.823485 | 0.250000 | 0.836039 | 0.977273 |
| pixel64 | 0.711538 | 1.605761 | 0.492308 | 0.498683 | 0.000000 | 0.552037 | 0.773485 |
| uniform | 0.500000 | 1.609438 | 0.200000 | 0.500000 | 0.500000 | 0.697403 | 0.500000 |

No-rarity improves full .903846→.919231; no-relative alone unchanged .903846. Credit-only .923077, so rarity accounts for most DEV gain (not a general rejection of set-conditioned evidence). Spatial-only equals credit rank and NLL, macro .818939→.840530, corrected tail improves, top1 .830769→.800000. Spatial minus credit rank bootstrap [-.015625,.015957]. Context alone worsens rank/NLL and worst 0; combined worsens rank .911538. None proves better confusion prediction; no selection using HOLD. Mechanistic collision correction is real but not a validated human readout. DINOv3 prior HOLD advantage remains.

## Exact Phase152 qualitative negative fixture

Recovered exact original selected.json from immutable results.tar.xz (Git blob 759bf2ade2171ecf410e5f445dd2117f5d5d4299; selected blob 866636109cbd80dab1290cccb1760726aa4d6ff9; XZ CRC64 verified). Original glyph-to-region mapping, all 36 GeoJSON polygons, area-clipped per pixel at 2x on 24x24 square with native 14px width centered by +5px, no registration/rescaling. Area conservation max error 8.526512829121202e-13. Same raster for all variants, not identical prior registered or rectangular Canvas render, no old score reconstruction claim. All 630 unordered directional-min margins, exact qualitative family membership from Phase152 review unchanged. No conventional font polygons processed this phase, no specificity admission. AUC reflects qualitative families only, not measured human confusions.

| Variant | Family rank AUC | Minimum margin | Five closest |
|---|---:|---:|---|
| cost | 0.532456 | 2.996039 | 57, d4, gv, kx, hp |
| credit | 0.592485 | 2.880049 | 57, d4, kx, y1, hp |
| no_rarity | 0.593158 | 2.895487 | 57, d4, kx, y1, hp |
| no_relative | 0.532222 | 2.980602 | 57, d4, gv, kx, hp |
| spatial_credit | 0.598743 | 4.059726 | 57, hp, eh, gv, y1 |
| context_credit | 0.596930 | 3.648707 | 57, y1, eh, hp, gv |
| joint_credit | 0.605526 | 4.676721 | 57, hp, eh, gv, o6 |

Dropping rarity improves qualitative family rank AUC .532456→.593158, spatial-only .598743, joint .605526. Margins also increase on this rejected alphabet, so increased minimum is not progress toward reading or qualification. Same closest 5/7 across variants, no rescue claim. Original immutable archive untouched. No generation.

## Decision and next

Keep structural spatial gate as candidate mechanism, not a selected validated observer. Cross-level context in this implementation weak/negative; don't add more shape-context bins or hand-pick weights to improve exposed outcomes. Main next decision: whether a physically interpretable shared-noise choice model can account for correct and wrong choices and calibrate actual pair risks, rather than arbitrary fixed rank probabilities. Evaluate full response on existing exposed DEV with reader and target crossfit and matched DINO/pixel controls; consider Gaussian noisy-template embedding with covariance derived from inter-template distances, audit non-Euclidean distortion and compare same-response likelihood against softmax and constant event baselines. No known-origin hurdle or conditioning on correctness at inference. Require further genuinely independent direct-choice evidence for any new model, with enough weak and worst pair coverage; 1shot binary category task not equivalent. No new acquisition unless necessary for that specific decision; no alphabet yet.

Reproduction: exact source Phase163 structural.js (a0a3c02a4c309e91c9eb8ee8105159f37c8b35b3), negative.js, Phase161/162 source bundle and input manifest, five bounded shards and combine; original connector execution; no local offline wrapper run. Phase163 negative-results.json 90f9291b5b6b4dc00bad48969de9e8695e5ff237. Aggregate tie audit separate. All source and results committed.
