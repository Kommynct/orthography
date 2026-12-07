# Phase127 pre-evaluation freeze

Source assets and MAT archive verified as in PROTOCOL.md. 6,860 selected trial rows (2,660 dev, 1,400 cal, 2,800 reserve); target widths .13278604716230824–5.48044231015345 deg. All 64 model/ridge fits complete, analytic directional derivative checks <1e-5 and optimizer success. The initial streaming subprocess request failed before execution; bounded synchronous runs succeeded, one batch timed out only after all fit files were written; separate freeze succeeded. No held-session scoring yet. Exact local calibration.json SHA256 9dc42ccbf6f68cefe1d3d710e634ffc2c467e2ef472e33e655081d019bcfa94b; local geometry.py SHA256 f4a0c79bf2e523286b6b6b198dfcd4cc7d161fedc7108ac79bb91b25ab7186b9, git blob b4f6d5976449b875c0e7f9e0e0bce52d1912d926. Both lapse and swap comparison included. Structural selected on calibration in all four folds, no evaluation-based selection.

| Model | All targets | Fold 0 | Fold 1 | Fold 2 |
|---|---:|---:|---:|---:|
| Baseline | 1.149575262 | 1.129699275 | 1.270017687 | 1.035228526 |
| Native | 1.137594315 | 1.120785292 | 1.262947374 | 1.019594803 |
| Physical | 1.143220912 | 1.123758726 | 1.272056780 | 1.021782970 |
| Structural | 1.135901437 | 1.118948129 | 1.260758346 | 1.017652555 |
| Combined | 1.136178933 | 1.119401468 | 1.261085056 | 1.017843851 |
| Pool | 1.137783716 | 1.121160671 | 1.262972472 | 1.020118086 |
| Lapse | 1.137116648 | 1.119789637 | 1.260773454 | 1.020797995 |
| Swap | 1.137391739 | 1.120173111 | 1.262184996 | 1.021401470 |

Source runner and full result transfer pending; no admission or synthesis.
