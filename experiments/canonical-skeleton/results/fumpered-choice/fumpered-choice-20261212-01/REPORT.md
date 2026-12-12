# Fumpered 3D transformation reference-set comparison — FAIL

[Mapping 48994141811](https://github.com/Kommynct/orthography/actions/runs/48994141811), archive 79af65ef8eacc4348a1ecb2694eee4ffae770701, mapping blob a0bc7582b9d12d78b51c4b9c584f243362eca8c5. Exact 128 stimulus names, 64 TIFFs match-1..8 and test-1..7-1..8, 64 PNGs 1..4-1..8-1..2. Only Exp1 TIFFs and responses evaluated. [Frozen protocol](../../../FUMPERED_TEXTURE_PROTOCOL.md); [prescore 48994361856](https://github.com/Kommynct/orthography/actions/runs/48994361856), archive 59b64fa97dea92513f3c1b02a9ded02b9e1d45e6, blob 0b61b8ed44cb843d3a2e01b07f2e97fb65c9eac9; all eleven actual 56x8 distance matrices verified. Fixed pre-outcome texture lead, HOG+LBP. Seven edge-contact images retained with original crop, not inferred missing contours. Physical visual angle not certified. No retired evaluation or protected outcomes.

[Run 48994562907](https://github.com/Kommynct/orthography/actions/runs/48994562907), frozen code commit 3dcd868c7a8c6fbd0b7b136fdaa0f82e04ef6003, result archive eccebd9145778ca1f94275bcef7f46fa61c0cb23, metrics blob 11bb947d3ea255a3663d50bed5fa853c050a76da. Thirteen tests passed. Source design exact: order and trial ID 1..56, test shape ID 1..7, class 1..8, every pair once per block and stable ID join, design SHA256 4593c172de0d160e15eb70f6558a66a12bc427eeef1147c69cd7beb78d548197. 16 archived blocks, eight reader groups, 896 opportunities (134 wrong, 0 omissions), compared with 1792 nominal opportunities described in article. No imputation. 14 crossed reader/base folds, 384 training/64 held rows each, 14 hashed NPZ predictions stored before held responses interpreted per fold. Correctness agrees with selected class. All selected response values DEVELOPMENT EXPOSED. Retire all Exp1 evaluation folds, not independent glyph evidence.

| Model | Full NLL | Wrong NLL | Absolute wrong bias | Max directed error | Severe recall |
|---|---:|---:|---:|---:|---:|
| Texture equal | 1.870370 | 2.140605 | .658160 | .303328 | .333333 |
| HOG pooled | 2.015005 | 2.068089 | .701136 | .198739 | .333333 |
| LBP | 1.730781 | 2.398245 | .617419 | .386536 | 0 |
| HOG registered | 2.058835 | 2.094242 | .719183 | .161975 | 0 |
| Optical mask | 2.073825 | 2.009626 | .723252 | .152961 | 0 |
| Optical luma | 2.074455 | 2.004005 | .722869 | .156748 | 0 |
| Pixel mask | 1.973607 | 2.045695 | .691937 | .205222 | .5 |
| Pixel luma | 2.023494 | 2.020352 | .702675 | .178182 | .166667 |
| Contour spatial | 1.995827 | 2.110616 | .696898 | .193333 | 0 |
| Contour local | 2.030083 | 2.083144 | .706817 | .204064 | 0 |
| Contour amount | 2.082552 | 1.972981 | .725289 | .131883 | 0 |
| Uniform | 2.079442 | 1.945910 | .725446 | .125000 | 0 |
| Response prior | 2.090998 | 2.008439 | .725446 | .146866 | .166667 |

Observed wrong rate .149554; texture predicted .807714. Texture lead beats all except LBP on paired full NLL, but wrong-choice superiority only against LBP; vs optical luma wrong CI [-.013547,.283545], vs uniform [.045523,.350252]. No comparator passes all five frozen checks. Absolute bias, directed error and severe recall tradeoffs remain substantial. LBP better full NLL but worse wrong NLL and zero severe recall. These are transformation judgments across fixed reference exemplars, not learned visual-identity confusion probabilities. Cannot infer absolute glyph error risk. No development admission, independent qualification or solver/generator work. Do not retune exposed Exp1. Other Fumpered experiments remain unopened; 2D source lineage/response coding unresolved.

Next: prioritize human-trained representations with demonstrable transferable structural alignment, new source families and exact prescores rather than repeated ad-hoc texture metrics. New literature candidate Bennett et al. 2024 (10.1167/jov.24.4.9): 10-choice identification of unfamiliar filtered textures with variable practice and delayed same/novel testing; no public original stimulus and selected-response archive verified. Dosher et al. 2023 (10.1167/jov.23.6.3): 8-choice spatial-frequency identification, useful mechanistic constraints but not glyph geometry; raw archive unverified. No private access or outreach. Keep independent acceptance, German seal, former Sable HOLD, reserves, negatives and inventory unchanged.
