# Phase186 — task-aware observer development evaluated, still NOT certified

**SYNTHESIS PAUSED. Observer, joint solver and fully learned reading claims NOT certified.** Original `ci/protocols/acceptance-v1.json`, `geometry_observer.py`, `independent_prescore.py`, `INDEPENDENT_PRESCORE_V1.json`, accepted glyph inventory, negative fixtures, reserves and failed classifications are unchanged.

## Latest test: task-aware evidence fusion v1 / geometric transfer v2

Only two **EXPOSED DEVELOPMENT** multiway behavior sources were used: Collins 2024 (11 readers, 9 visual choices, 15,840 opportunities / 15,679 selections / 8,732 wrong / 161 omissions; approximate raster), and Sablé-Meyer (50 already-exposed DEV readers, 6 delayed matching choices, 3,400 selections / 65 wrong; original source images, uncertain deployed scale). The 75 Sablé-Meyer HOLD readers and all German 2023 human response arrays remain **UNOPENED**.

The preregistered source-only IQR-normalized and rank-based [v2 experiment](experiments/canonical-skeleton/TASK_FUSION_V2_PROTOCOL.json), [full exposed result](experiments/canonical-skeleton/results/task-fusion-v2/fusion-v2-exposed-iqr-20261211/results.json), [report](experiments/canonical-skeleton/results/task-fusion-v2/fusion-v2-exposed-iqr-20261211/REPORT.md), [successful public Actions 48875606458](https://github.com/Kommynct/orthography/actions/runs/48875606458), result commit `59a7a7338e91176779d6332e51beb3638a294680`. **Ten tests** passed in [Actions 48875462898](https://github.com/Kommynct/orthography/actions/runs/48875462898); v2 full run also passed.

| Conditional wrong-choice NLL, lower is better | Collins | Sablé-Meyer |
|---|---:|---:|
| Separate raw / IQR calibration | **1.803441** | **1.259947** |
| Fully shared IQR calibration | 1.803525 | 1.387416 |
| Equal-source-average IQR pooling | 1.837265 | 1.274179 |
| Shared offered-set rank | 1.806045 | 1.439557 |
| Uniform-wrong control | 2.079442 | 1.609438 |

Reader-bootstrap (fixed fitted folds) shared IQR vs separate wrong-NLL delta: Collins 95% [−0.000389, +0.000549], Sablé-Meyer [−0.042778, +0.279254]; Sablé sample has only 65 errors. Equal-family pooling **degrades Collins**, CI [+0.011126, +0.056001]. Rank-shared **degrades Sablé**, CI [+0.091131, +0.265002]. None of these measures unseen-family transfer. Original Collins v3 independently failed predeclared advancement and remains classified FAILED.

**Serious uncorrected tails:** Collins O1S2→O2S2 476/1743 observed vs model ≈286 expected; Sablé-Meyer worst supported directed pair 9/26 vs ≈0.38 expected. Poor individual-pair absolute calibration persists despite better conditional likelihood than uniform. No shared model promoted.

## Identifiability / why additional data are necessary

Source family and task are *perfectly confounded*: one family appears only in nine-way identification and one only in six-way delayed matching. A design with intercept, family and task columns has rank 2, not 3. Differences in betas are therefore NOT separately attributable to sensory features, geometry reconstruction, set size, learning, task, response bias or participant effects. Geometry-only re-scaling changes units but not this confounding. Binary correctness identifies only total error; no individual wrong rival is identified without extra assumptions.

[German et al. 2023](https://osf.io/download/fhdy6/) original 320 images and NumPy **headers only** were verified previously (ZIP SHA256 `3d25f662a879795c6b1a0c6eaa8acb782bc19e2c537c525e217ae8dc09587609`), but source family overlaps exposed Devanagari, display viewing geometry unknown and exemplar-aware prospective prescore missing; **all choices SEALED**. [Pelli et al. 2006 Yung fonts](https://www.denispelli.com/pubs/yung-win.zip) original source ZIPs verified [Actions 48872432771](https://github.com/Kommynct/orthography/actions/runs/48872432771), no human wrong-choice logs. Auckland aggregates, Omniglot geometry and binary novel shape tasks do not fill the missing responses. Full [evidence audit](experiments/canonical-skeleton/ONLINE_EVIDENCE_AUDIT_20261211.md), authoritative [exposure ledger](history/DATA.md).

## Next justified research

Do **not** retune already exposed results to force sharing. To identify source/task differences, seek a legitimate crossed **source family × task** multiway experiment (at least two unfamiliar glyph families tested in both identification and delayed matching at verified retinal size, with actual 3+ learned identity responses, omissions and independent readers). To pass frozen observer acceptance, also require genuinely source-disjoint prospective outcome-blind wrong-identity validation and uncertainty/negative controls; **two source families in a crossed development study would not automatically satisfy the independent gate**. Joint solver certification separately blocks synthesis.
