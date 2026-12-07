# Frozen Phase125 calibration

Development 864 fixation-valid responses (175 fixation breaks); calibration 144 valid (36 fixation breaks). No missing or invalid responses among these, raw response-category/accuracy parity exact. Development 6 readers × 48 items × 3 blocks, calibration 3 × 16 × 3. Target-match takes precedence if a flanker repeats the target. Source reader IDs not published. Standardization development-only (binary VF/word uncentered); mean [0.47337962962962965,0.608812066914076,2,0.5,7.886885847961479,7.798601947803666,3.547207032238193], sd [0.4992908529918664,0.41493751138433,0.816496580927726,0.5,1.0249113466315931,1.2768450168187397,2.195628350327964]. Choice logits shared response bias, regularized target-response pair effects, global unpenalized correct intercept, other coefficients L2. Model C physical left/right plus one farther-from-fixation indicator; B counts both flanker occurrences; target excluded from flanker indicator. E separate context coefficients for left/right wrong-flanker matches. Gradient directional finite differences at deterministic nonzero parameters pass absolute 1e-5 for each model. Every L-BFGS-B fit successful.

| Model | ridge 2 | ridge 12 | ridge 48 | selected ridge |
|---|---:|---:|---:|---:|
| A | 1.4698510568 | 1.4918849405 | 1.5209365094 | 2 |
| B | 1.3426676974 | 1.3712888687 | 1.4484769906 | 2 |
| C | 1.3438872422 | 1.3751825549 | 1.4539305973 | 2 |
| D | 1.3905565248 | 1.4065707663 | 1.4658481664 | 2 |
| E | 1.4239234566 | 1.4219204911 | 1.4668000155 | 12 |

Select B (symmetric flanker match) by prespecified calibration log loss. Even B predicts correct .84336 vs observed .70139, left-only .02137 vs .09028, right-only .02306 vs .07639, other .11221 vs .13194. Calibration failure visible before evaluation. Correctness loss A .60821 B .61349, wrong conditional NLL A 2.88551 B 2.44189. No observer admission. Weights archive SHA256 3421e9c91f253dd0709e4d0d578e03b3b553e10a09016520b2db090083e40cbe (local exact bytes retained for immediate evaluation); all five model coefficients frozen by hash before opening reserve outcomes. No refit or selection on evaluation. Standalone replay source and evaluation aggregates to be committed; no participant rows redistributed.
