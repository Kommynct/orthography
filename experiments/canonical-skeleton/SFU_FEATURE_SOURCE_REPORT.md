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
