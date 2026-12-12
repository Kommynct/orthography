# SFU learning-induced feature attention — source-only recovery

[Public CPU audit 48952236276](https://github.com/Kommynct/orthography/actions/runs/48952236276), source implementation d21a7bf38dbb137d6e3639a1a4c523dcbf8806a0, archive f486b0f2b4955e3cf190e8b0b6b63af289b17d5c. [Manifest](results/recognition-source/recognition-source-sfu-20261212-01/source.json). No participant outcome values parsed; no protected sources. Not an independent witness.

The [official lab publications page](https://www.sfu.ca/cogscilab/publications.html) links its [public GitHub repository](https://github.com/SFU-Cognitive-Science-Lab/Public/tree/7cb7bddb74da859080513997ba552caeb9a709f6). McColeman et al. 2014 ([DOI](https://doi.org/10.1371/journal.pone.0083302)) provides ten visual category-learning experiments, including fixed relevant binary features and continuous feature conditions. Dolguikh et al. 2021 ([DOI](https://doi.org/10.1371/journal.pone.0259517)) explicitly identifies six partly overlapping source datasets with response-phase/feedback gaze; never presume independent readers across these publications. Task is learned category assignment, not identity recognition. Source code ACLpredictions.m and getFixationWeights.m at the pinned lab commit explicitly distinguish selected and correct category, feature values and response/feedback phase feature fixation durations. The code references several experiments; do not infer their row coverage from the code.

Three exact public files streamed, Git blob verified and SHA256 recorded, headers only:

| File | Bytes | Choice/target | Other fields |
|---|---:|---|---|
| FB2data.txt | 3216972 | Response/CorrectResponse | Subject, TrialID, Feature1–3Value, TrialAccuracy, phase timing, BadGaze |
| FB3data.txt | 2255467 | Response/CorrectResponse | Same schema |
| SubjectTableAllCombinedcsv.csv | 53413987 | SubjectResponse/CorrectCategory | Subject, Trial, TrialPhase, FuncRel, Duration, ExperimentName, gaze coordinates |

First two files have SHA256 f1d77beae660d2fffdddd600276c65922163bc0892a9dc598d0117faebbf16a6 and 06f6f26dd7906d4afb493183fb40b6207ac03bd04ed9e475d7a8b8160abfc9df; combined archive SHA256 060826f92a4773b2c5ae9c2398a4981ace5cd596158cb6702310e150b34bb355. Combined gaze rows are not trial opportunities; validate join keys, phase and timing, and absent gaze trials before using. Never export raw reader/coordinate/outcome records. FB2/FB3 source-to-paper mapping unresolved; no source parity claim.

Original paper-linked Summit item pages were accessible from public Actions despite browser crawler block:

| Item | Title | Linked archive |
|---|---|---|
| 12716 | Stimulus specific association with learning dependent feedback | Asset.zip |
| 12715 | Probability gain versus information gain in category learning: eye movements | 5to1.zip |
| 12719 | Speed-Accuracy Trade-offs in Category Learning | SATO.zip |
| 11827 | 4 category continuous dimension learning | sfu_cogscilab_experiment3-4.zip |
| 12718 | 2 category continuous dimension learning | Oris2.zip |
| 21376 | Feedback phase/code | HTTP 404 |

Exact download links in manifest. No archive bytes retrieved yet. Next bounded archive-directory/header/asset audit, certify task mappings, actual category options, feedback labels, category features and complete trial opportunities before outcome access. Distinguish learning from recognition; estimate attention weighting as complementary mechanism evidence only. Do not assume phase-4 postresponse gaze is available to predict same-trial response; use only previous feedback/response-phase features and separate conditional mechanistic analysis. Treat missing gaze as missing, not no attention. Need appropriate prospective feature attention comparison, within-reader history without future leakage, held reader and held structure or experiment where warranted. No numerical transfer or glyph qualification.

Independent direction: Richler et al. 2019 (DOI 10.1037/rev0000129) tests five novel object categories, 30 training/50 test exemplars, two views; training game identity matching, not direct named-identity recognition. Actual training logs unavailable/unverified; no source-level independence claim from Hooper's Greebles/Ziggerins. Chua/Gauthier trained Sheinbugs remains a source search lead, no verified raw archive. Neither qualifies.

## Bounded archive/design audit and evaluation (2026-12-12)

[48955122771](https://github.com/Kommynct/orthography/actions/runs/48955122771), archive d54c117a1195a908cfc2d3c66cea3d828434ee57, source manifest blob f4ee367369d0a0e7a49039b6ae4964a08e9e5e6f: all five ZIP directories recovered by bounded ranges, four three-CSV archives and one large SQL-only archive. No full ZIP hash or source image assets; CSV member range/header retrieval not certified. SQL download skipped. FB2 29663 trials/140 groups, FB3 20862/99. No duplicate or missing design key. [48955338197](https://github.com/Kommynct/orthography/actions/runs/48955338197) seven tests pass, strict late-duration check fails before outcome access. Corrected [48955453831](https://github.com/Kommynct/orthography/actions/runs/48955453831), archive ec24919a5bafda63d7f3bcdd5433e13aa2ab46e6, source.json blob 73a0c418444c756a2e847c053e8703c033cee16b: seven late rounded-zero durations, all first144 timing groups fixed 1/9 seconds. Exact FB2 conditional relevance and FB3 fixed relevance. Complete blocks 24 trials, three offers of every state. All 26804 gaze trial keys match exact choice-table target keys without disagreement; gaze record missing on 23721 trials. No durations or coordinates interpreted. No exact feature-location/feedback/display certification. No witness qualification.

Frozen [SFU_LEARNING_PROTOCOL.md](SFU_LEARNING_PROTOCOL.md) and [evaluation](results/sfu-learning/sfu-learning-20261212-01/REPORT.md) completed, all lead admissions fail. Category learning only, first144 response values DEVELOPMENT EXPOSED; no gaze interpretation or raw export. No reuse of these exposed folds for tuning.
