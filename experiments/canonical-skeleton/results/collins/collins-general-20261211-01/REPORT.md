# Collins 2024: directed human-confusion development

**NONQUALIFYING.** Exposed 9-stimulus, one-family dataset; no original deployed pixels.
Reader-held-out only; rankings and calibrated probabilities cannot validate another glyph family.

## Verified source

891 cells, 15840 presentations, 15679 choices: 6947 correct, 8732 wrong selections, 161 omissions.
Missing entries were not assigned guessed responses. Absolute wrong choice risk is measured per presentation, not per recorded choice.

## Approximate stimuli

See [nine-image SVG](approximate_stimuli.svg) and [PNG](approximate_stimuli.png).
O1/O2/O3 = 35/45/55 degrees; S1/S2/S3 = 2.4/2.8/3.2 cm radius; 5.7-cm centered line. Line placement, physical-pixel scale, width, polarity and original raster are unverified. Do not claim source image parity.

## Leave-one-reader-out predictions (development only)

| Model | Full 9-choice NLL (lower) | Wrong-choice NLL | Absolute wrong MAE | Directed top-10 recall | Asymmetry sign |
|---|---:|---:|---:|---:|---:|
| parameter_geometry | 1.7049 | 1.8213 | 0.1502 | 0.50 | 0.74 |
| anchored_optical | 1.7207 | 1.8617 | 0.1441 | 0.90 | 0.80 |
| canonical_pose | 1.7469 | 1.8933 | 0.1515 | 0.20 | 0.74 |
| identity_bias | 1.8297 | 2.0262 | 0.1656 | 0.20 | 0.80 |
| canonical_invariant | 2.0267 | 2.3372 | 0.1865 | 0.00 | 0.83 |
| uniform | 2.1972 | 2.0794 | 0.3294 | 0.10 | 0.00 |
| response_prior | 2.2006 | 2.0178 | 0.3286 | 0.20 | 0.80 |

Null baselines: uniform; target-independent off-target response popularity; identity-vs-rival plus response bias. Parameter geometry uses the generating parameters and is not a deployable arbitrary-glyph observer.

All probability fits use only 10 training readers per fold. Features use reconstructed geometry; the true choice counts never construct geometry.
Absolute risk includes train-only omission estimates; model does not label omissions.

## Directed failures (largest observed errors)

| Target | Chosen rival | Actual of 1760 | Invariant expected | Pose expected | Optical expected |
|---|---|---:|---:|---:|---:|
| O1S2 | O2S2 | 476 | 77.4 | 228.3 | 434.6 |
| O1S1 | O2S1 | 447 | 77.5 | 323.9 | 409.3 |
| O3S3 | O2S3 | 420 | 77.4 | 246.2 | 360.8 |
| O2S1 | O3S1 | 375 | 77.5 | 221.6 | 297.6 |
| O1S3 | O2S3 | 349 | 77.4 | 246.5 | 359.6 |
| O3S2 | O2S2 | 312 | 77.4 | 229.7 | 405.8 |
| O2S2 | O3S2 | 309 | 77.4 | 152.8 | 293.7 |
| O2S3 | O1S3 | 293 | 77.4 | 151.5 | 243.1 |
| O2S3 | O3S3 | 255 | 77.4 | 156.9 | 240.8 |
| O3S1 | O2S1 | 233 | 77.5 | 273.8 | 344.3 |

## What remains unverified

1. Reconstructed schematic is not original deployed stimulus pixels; viewing conditions and stroke geometry uncertain (0.6cm illustrative width). Differences are hypotheses, not physical-ground-truth parity.
2. Single nine-shape circle/line family; all eleven reader folds share identities and display. No source-family transfer, trained unfamiliar alphabet, text speed or crowding inference.
3. Aggregate confusion matrices omit trial order, exposure effects, RT, and actual omitted-choice identity. Reader random effects and target-conditional omission behavior are not identifiable robustly.
4. No tuning against independent reserves or accepted glyphs; no Phase186 gate change.

## Next decisive experiment

Freeze observer and source/disjoint evaluation protocol before collecting an independent unfamiliar-letter family with exact displayed pixels, complete target-to-chosen responses and readers not used in fitting. Public direct downloads remain unverified; do not treat Collins reader splits as that qualification.
