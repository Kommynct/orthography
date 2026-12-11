# Structured full-choice uncertainty — exposed development only

No qualification. Synthesis paused.

Result SHA256: ed7658ee3ed930e32a7374dfdd3372ea7b4566520f018346cd84a91156f8dd58

Development success: False

| Source | Model | Full NLL | Wrong NLL | Top10 recall | Worst risk observed / predicted |
|---|---|---:|---:|---:|---:|
| collins | binding | 1.732015 | 1.869701 | 0.800 | 0.273092 / 0.228125 |
| collins | complete | 1.731901 | 1.866702 | 0.800 | 0.273092 / 0.201868 |
| collins | complete_transfer | 4.195811 | 4.941680 | 0.800 | 0.273092 / 0.080527 |
| collins | erasure | 1.731901 | 1.866702 | 0.800 | 0.273092 / 0.201863 |
| collins | intact | 1.731997 | 1.869702 | 0.800 | 0.273092 / 0.228102 |
| collins | optical_full | 1.730758 | 1.869287 | 0.800 | 0.273092 / 0.222212 |
| collins | optical_separate | 1.696262 | 1.803441 | 0.900 | 0.273092 / 0.164374 |
| collins | permuted | 1.850562 | 2.079441 | 0.000 | 0.273092 / 0.070009 |
| collins | prior_separate | 1.696262 | 1.803441 | 0.900 | 0.273092 / 0.164374 |
| collins | uniform | 2.197225 | 2.079442 | 0.200 | 0.273092 / 0.111111 |
| sable | binding | 0.126229 | 1.371033 | 0.200 | 0.346154 / 0.040435 |
| sable | complete | 0.118847 | 1.228840 | 0.000 | 0.346154 / 0.010568 |
| sable | complete_transfer | 0.523162 | 1.445047 | 0.100 | 0.346154 / 0.137949 |
| sable | dino_full | 0.104960 | 0.609482 | 0.200 | 0.346154 / 0.123659 |
| sable | erasure | 0.118847 | 1.228841 | 0.000 | 0.346154 / 0.010569 |
| sable | intact | 0.126229 | 1.371032 | 0.200 | 0.346154 / 0.040435 |
| sable | optical_full | 0.126687 | 1.404865 | 0.000 | 0.346154 / 0.019480 |
| sable | optical_separate | 0.117947 | 1.153913 | 0.100 | 0.346154 / 0.013143 |
| sable | permuted | 0.126806 | 1.626156 | 0.000 | 0.346154 / 0.004957 |
| sable | prior_separate | 0.119974 | 1.259947 | 0.200 | 0.346154 / 0.014476 |
| sable | uniform | 1.791759 | 1.609438 | 0.100 | 0.346154 / 0.166667 |

All results, checks, calibration and parameter profiles in results.json. No family-population uncertainty claim.
