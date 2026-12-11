# Absolute-risk reliability — exposed development only

No fitting, no protected data, no qualification.

Result SHA256: 63c91dac0840ba68a75d84ef7019f99832a24ddad3cbfdfd6cede33ed86a2851

Supported pairs: 499; nonzero: 24; covered errors: 63
Top1 agreement across disjoint reader halves: {'n': 1000, 'mean': 0.349, 'q025_q50_q975': [0.0, 0.0, 1.0]}
Valid top10 splits: 976/1000
Top10 recall: {'n': 976, 'mean': 0.5882172131147541, 'q025_q50_q975': [0.4375, 0.6, 0.7]}

## Required zero-error support (illustrative, not acceptance thresholds)

| Simultaneous pairs | 1% | 2% | 5% | 10% |
|---|---:|---:|---:|---:|
| 1 | 368 | 183 | 72 | 36 |
| 499 | 986 | 491 | 194 | 94 |
| 1260 | 1078 | 536 | 212 | 103 |

## Historical prediction discrepancies against conservative simultaneous risk intervals

| Model | Below interval | Above interval |
|---|---:|---:|
| dino | 0 | 2 |
| credit | 2 | 0 |
| spatial | 2 | 0 |
| energy_credit | 1 | 0 |
| energy_spatial | 1 | 0 |
| probability_credit | 1 | 0 |
| probability_spatial | 1 | 0 |

All pair intervals, split distributions, historical pair diagnostics and exact provenance in results.json. Overlapping repeated splits are descriptive; interval assumptions and scope are in protocol. No inference of independent observer qualification.
