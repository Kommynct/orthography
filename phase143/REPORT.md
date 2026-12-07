# Phase143 — corresponding parts: conditional success, whole-shape specificity failure

## Data and execution

Use the already supplied Tiedemann archive (Zenodo 5230306, SHA256 d955964c36804e72836598d866eca29fdf5a57dfbefffd1b263357a4a49336e4). No new source acquisition for this phase. Phase142 used exact contour and categorical responses, but local feature weighting failed held families. Exp4 provides 2400 actual marked-part trials, 569 ordered stimulus pairs, 88 shapes, maximum 12 paired parts. Actual paired marked boundary coordinates match the archived source geometry exactly; no corr_seen/marks-exist discrepancies. Family split DEV 853, CAL 681, HOLD 866, both-family HOLD subset 343. Correspondence assignment endpoint conditional on at least two marked pairs: total 772, CAL 192, HOLD 228 (both HOLD 162). Reader IDs from the per-shape slots cannot be verified; no claim of reader-held independence. Full binary endpoint has no human annotations as predictors.

Exact source and coefficients frozen at 43aca9111c4670111583e815a821c3582196f680 before held outcomes were scored. Source, frozen JSON, evaluation JSON are in evidence.tar.xz, SHA256 50d888364362ee3d70ac8a92400e727190134d65f252f8d8c9bff2993f29a97c, Git blob 328a5f24780cc77df9fe066ec6fa4152a9f25e41. No raw subject responses redistributed. Installed Python libraries from Phase142 unchanged. Run from extracted Phase143 directory with Phase142 readout.py extracted separately:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python parts.py /path/One_shot_drawing_task.zip /path/phase142 fit /tmp/new_frozen.json
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python parts.py /path/One_shot_drawing_task.zip /path/phase142 eval /tmp/new_evaluation.json frozen.json

One initial assertion bug compared a partially built brute force vector against the full vector; fixed before model fitting, not a change to likelihood or split. Exact subset-DP log-permanent verified against exhaustive k=4 assignments, absolute gradient error 2.454e-7. Every model/ridge fit converged; ridge 1 selected on calibration for all. See FROZEN.md for calibration. Marked-part features use size, normalized position, local distance/eigenvalue/turn features and sorted relative centroid-distance distribution over provided partition. These are additive per-edge costs with exact one-to-one normalization, not exact pairwise graph matching or general part discovery. Whole shape arc evidence uses aligned-length intervals from 32 arc samples at 8/16/24 point extents, normalized 12-point pair distance features; no requirement that arc chord lies inside shape. Invariant to reflections and rotation locally; a limitation for identity. No absolute contrast, timing, or full crowded recognition inference. No independent checkout replay performed.

## Results

Conditional assignment NLL per actual marked permutation (lower better):

| Held split | n | Uniform | Position | Local | Relational |
|---|---:|---:|---:|---:|---:|
| At least one held family | 228 | 2.069085 | 1.164663 | .900294 | .774186 |
| Both families held (subset) | 162 | 2.234782 | 1.018143 | .737989 | .590966 |
| Same category | 158 | 2.266858 | .961332 | .701328 | .565179 |
| Different category | 70 | 1.622685 | 1.623612 | 1.349388 | 1.245945 |

HOLD MAP mean pair fraction .794846/.823162/.843421 and complete assignment .758772/.767544/.802632 (position/local/relational). Pair fractions are per-trial decision accuracy, not marginals. Conditional NLL improves 33.5% relative to position, 14.0% relative to local. This demonstrates coherent matching benefit given actual human-marked regions, not that automatic proposal or glyph recognition works. Family rows share readers/shape pairs; no independent-trial significance claims.

Full binary correspondence-exists NLL:

| Held split | n | Native | Structure | Arc |
|---|---:|---:|---:|---:|
| At least one held | 866 | .804550 | .815364 | .732738 |
| Both held (subset) | 343 | .535587 | .530737 | .516973 |
| Same category | 300 | .450684 | .439862 | .456984 |
| Different category | 566 | .992111 | 1.014394 | .878898 |

HOLD observed .474596 vs arc predicted .669190; different-category observed .287986 vs arc .644107. Pooled held binary NLL is worse than constant half probability (.693147). Different category is a diagnostic stratum, not a predictor. Full shape existence model is insufficiently specific; coarse local arc evidence overestimates shared structure. Conditional assignment model cannot be deployed with oracle human marks. Do not replace recognition observer or run a new 36-way synthesis using these scores alone.

## Online-first next acquisition

Exp2 and Exp3 already acquired inspected: Exp2 normalized aggregate ratings/stderrs available but per-reader tables are opaque MATLAB objects. Exp3 cat_membership_dat.mat 15 entries of opaque table objects; idxs_used.mat has explicit 320x2 numeric identities, not verified numeric category outcomes. Do not invent trial responses or claim reader-held validation. Exp6 family outcomes have already been exposed in Phase142. Need independent geometry-linked categorization under sample-set variation to distinguish genuine identity specificity from generic local overlap. Source identified previously Phase136/141; reverified indexed Zenodo record and data article DOI 10.1016/j.dib.2020.105302 (2020), https://pmc.ncbi.nlm.nih.gov/articles/PMC7044642/ and https://zenodo.org/records/3628659. 500 observers, 20 novel shape classes, 20 main judgments per observer plus two catch trials, one or 16 sample contexts, distinct within-class variation, MATLAB raw human yes/no and stimulus reconstruction code. Request only `1shot_2020.zip` (151.9 MB, MD5 6d66a2320cda72661d8ff1e93e51e391). Direct curl fails DNS; direct web open fails, indexed record confirms filename/hash. Need actual archive schema, exact geometry/reconstruction, verified response semantics and prospective held family+reader splits; no blind reuse of exposed Tiedemann data. This is independent category-generalization evidence, not a reading or crowding gate. Phase140 bespoke test still deferred. Preserve acceptance-v1, Phase119, and all gate statuses. No synthesis or old seed reuse.
