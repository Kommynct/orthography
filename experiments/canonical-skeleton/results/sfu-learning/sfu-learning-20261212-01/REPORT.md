# SFU prequential category learning — development failure

Frozen protocol [SFU_LEARNING_PROTOCOL.md](../../../SFU_LEARNING_PROTOCOL.md), freeze 57522b43ab3898760a21f0af401597a39090c74e; request be3587de5eba228954d52ac3ba79a20b44489ad9; [Actions 48955708852](https://github.com/Kommynct/orthography/actions/runs/48955708852) passed tests and evaluation; archive d256fda2e99244cedac067272457b5c640e44012; [learning.json](learning.json) blob 6acd935a582d26f2945a421bedd5ba4927d4317e.

Complete first-144 primary cohort: 213 experiment-local reader groups, 30672 trials, 13135 wrong choices. Partial prefixes separately scored: 26 groups, 2301 trials, 1085 wrong choices. All 32973 interpreted prefix outcomes DEVELOPMENT EXPOSED. Source total 50525 recorded trials, 239 experiment-local groups. No raw reader/response/gaze export, no protected reads. The actual committed protocol uses the complete-prefix primary cohort (not all recorded trials); partial-prefix scoring is sensitivity, not evidence that incomplete sessions are missing at random. Tail outcomes not interpreted. Cross-experiment participant overlap unverified, so transfer is across task structures, not proven independent readers.

Both tasks map eight visual binary states to four named response categories. FB2 relevance switches by feature 1; FB3 fixed first two features. Exact category maps and histories certified; actual feedback/display and original feature raster not certified. Conditional on preceding recorded correct labels, not actual perceived feedback. No current target label, future target labels, gaze data or individual responses in sequential history predictors. All models fit the same four response calibration parameters on training outcomes. No measured attention inference.

| Experiment / evaluation | Model | Full NLL | Wrong NLL | Absolute bias | Worst directed pair error | Worst condition-bin error | Severe recall |
|---|---|---:|---:|---:|---:|---:|---:|
| Feedback2 / complete | prior | 1.386409 | 1.098622 | 0.301882 | 0.145175 | 0.494840 | 0.000000 |
| Feedback2 / complete | exemplar | 1.149280 | 1.098612 | 0.000905 | 0.058699 | 0.043927 | 0.000000 |
| Feedback2 / complete | naive_bayes | 1.142347 | 1.082544 | 0.000021 | 0.051118 | 0.039190 | 0.333333 |
| Feedback2 / complete | global_pair | 1.156609 | 1.094124 | 0.024736 | 0.037103 | 0.066292 | 0.333333 |
| Feedback2 / complete | hierarchical | 1.150496 | 1.098319 | 0.000219 | 0.058461 | 0.040871 | 0.000000 |
| Feedback2 / complete | joint_rule | 1.150444 | 1.098253 | 0.000063 | 0.057716 | 0.042444 | 0.333333 |
| Feedback2 / complete | static_rule | 1.142399 | 1.083322 | 0.000161 | 0.049795 | 0.051673 | 0.000000 |
| Feedback2 / complete | shuffled_rule | 1.210895 | 1.117704 | 0.098199 | 0.202532 | 0.175185 | 0.333333 |
| Feedback2 / shorter_prefix | prior | 1.386704 | 1.099250 | 0.311641 | 0.185562 | 0.595054 | 0.000000 |
| Feedback2 / shorter_prefix | exemplar | 1.116125 | 1.098612 | 0.006484 | 0.121046 | 0.126657 | 0.000000 |
| Feedback2 / shorter_prefix | naive_bayes | 1.110723 | 1.085934 | 0.005973 | 0.107984 | 0.132249 | 0.000000 |
| Feedback2 / shorter_prefix | global_pair | 1.121622 | 1.077769 | 0.037428 | 0.084250 | 0.177301 | 0.333333 |
| Feedback2 / shorter_prefix | hierarchical | 1.116386 | 1.098392 | 0.005886 | 0.119908 | 0.128826 | 0.333333 |
| Feedback2 / shorter_prefix | joint_rule | 1.115959 | 1.097340 | 0.005619 | 0.119319 | 0.129215 | 0.333333 |
| Feedback2 / shorter_prefix | static_rule | 1.111861 | 1.086834 | 0.003142 | 0.111314 | 0.139610 | 0.000000 |
| Feedback2 / shorter_prefix | shuffled_rule | 1.154856 | 1.079344 | 0.097982 | 0.208455 | 0.291154 | 0.666667 |
| Feedback2 / transfer_from_Feedback3 | prior | 1.386318 | 1.098566 | 0.301747 | 0.145202 | 0.494817 | 0.000000 |
| Feedback2 / transfer_from_Feedback3 | exemplar | 1.150988 | 1.098612 | 0.046629 | 0.073995 | 0.111579 | 0.000000 |
| Feedback2 / transfer_from_Feedback3 | naive_bayes | 1.143783 | 1.084213 | 0.046599 | 0.062044 | 0.091712 | 0.333333 |
| Feedback2 / transfer_from_Feedback3 | global_pair | 1.166523 | 1.099031 | 0.076444 | 0.096074 | 0.120403 | 0.666667 |
| Feedback2 / transfer_from_Feedback3 | hierarchical | 1.172120 | 1.098162 | 0.088628 | 0.087754 | 0.170599 | 0.000000 |
| Feedback2 / transfer_from_Feedback3 | joint_rule | 1.151624 | 1.098325 | 0.047235 | 0.073396 | 0.103812 | 0.666667 |
| Feedback2 / transfer_from_Feedback3 | static_rule | 1.144060 | 1.085363 | 0.046233 | 0.062866 | 0.092843 | 0.000000 |
| Feedback2 / transfer_from_Feedback3 | shuffled_rule | 1.279740 | 1.133886 | 0.093071 | 0.254644 | 0.217382 | 0.000000 |
| Feedback3 / complete | prior | 1.386407 | 1.098572 | 0.350203 | 0.153924 | 0.506984 | 0.000000 |
| Feedback3 / complete | exemplar | 1.074912 | 1.098612 | 0.000834 | 0.036960 | 0.050420 | 0.000000 |
| Feedback3 / complete | naive_bayes | 1.072567 | 1.093048 | 0.000321 | 0.022383 | 0.064336 | 0.333333 |
| Feedback3 / complete | global_pair | 1.075317 | 1.098564 | 0.002191 | 0.036318 | 0.055153 | 0.333333 |
| Feedback3 / complete | hierarchical | 1.081890 | 1.100832 | 0.008065 | 0.023800 | 0.076501 | 0.000000 |
| Feedback3 / complete | joint_rule | 1.075146 | 1.098328 | 0.002144 | 0.036047 | 0.056391 | 0.333333 |
| Feedback3 / complete | static_rule | 1.073634 | 1.094090 | 0.000303 | 0.023312 | 0.081589 | 0.333333 |
| Feedback3 / complete | shuffled_rule | 1.090577 | 1.109127 | 0.018515 | 0.064812 | 0.113176 | 0.000000 |
| Feedback3 / shorter_prefix | prior | 1.386017 | 1.098109 | 0.201306 | 0.127901 | 0.472265 | 0.000000 |
| Feedback3 / shorter_prefix | exemplar | 1.316794 | 1.098612 | 0.130883 | 0.146499 | 0.484302 | 0.333333 |
| Feedback3 / shorter_prefix | naive_bayes | 1.303954 | 1.093700 | 0.120449 | 0.133388 | 0.480883 | 0.000000 |
| Feedback3 / shorter_prefix | global_pair | 1.313153 | 1.096351 | 0.132045 | 0.145120 | 0.486347 | 0.000000 |
| Feedback3 / shorter_prefix | hierarchical | 1.294311 | 1.095238 | 0.090740 | 0.129988 | 0.462788 | 0.000000 |
| Feedback3 / shorter_prefix | joint_rule | 1.313118 | 1.095568 | 0.132417 | 0.145175 | 0.485700 | 0.000000 |
| Feedback3 / shorter_prefix | static_rule | 1.299356 | 1.092939 | 0.111023 | 0.132322 | 0.476628 | 0.000000 |
| Feedback3 / shorter_prefix | shuffled_rule | 1.282231 | 1.088226 | 0.040453 | 0.120778 | 0.424212 | 0.333333 |
| Feedback3 / transfer_from_Feedback2 | prior | 1.386424 | 1.098574 | 0.350292 | 0.153951 | 0.507002 | 0.333333 |
| Feedback3 / transfer_from_Feedback2 | exemplar | 1.072886 | 1.098612 | 0.045043 | 0.052236 | 0.099622 | 0.000000 |
| Feedback3 / transfer_from_Feedback2 | naive_bayes | 1.070343 | 1.093295 | 0.045952 | 0.036880 | 0.095669 | 0.000000 |
| Feedback3 / transfer_from_Feedback2 | global_pair | 1.077035 | 1.098645 | 0.006395 | 0.039029 | 0.112257 | 0.000000 |
| Feedback3 / transfer_from_Feedback2 | hierarchical | 1.159513 | 1.106509 | 0.187889 | 0.095864 | 0.275310 | 0.000000 |
| Feedback3 / transfer_from_Feedback2 | joint_rule | 1.072722 | 1.098322 | 0.045396 | 0.051852 | 0.098600 | 0.333333 |
| Feedback3 / transfer_from_Feedback2 | static_rule | 1.071598 | 1.094554 | 0.046305 | 0.035663 | 0.102156 | 0.333333 |
| Feedback3 / transfer_from_Feedback2 | shuffled_rule | 1.264919 | 1.133458 | 0.272264 | 0.190233 | 0.392698 | 0.000000 |

All six cohort-level lead admissions false. Joint-rule beats shuffled rule on every fixed check in both complete and both transfer evaluations, but fails primary comparisons against naive Bayes, exemplar, global pair and static rules. No lead admission. Naive Bayes has best full NLL in both complete experiments; its wrong NLL and pair errors are also lower than the adaptive lead. FB2 joint-rule hierarchical posterior mass .737595 first24, 1 last24; FB3 .230774 first24, 5.60e-19 last24. Model correctly infers task structure, not sufficiently human-aligned wrong-category predictions. Complete FB2/3 lead maximum directed risks .057716/.036047 vs naive Bayes .051118/.022383. Severe recall .333333 for both. FB3 partial cohort lead absolute bias .132417 and max condition error .485700; completion selection matters. No numeric transfer to glyphs, no further tuning exposed folds.

Reporting limitation: implemented condition metric pools wrong rates within feedback condition and 24-trial bin, rather than fully crossing those bins with target/rival identities; pooled directed stimulus-to-rival category risk is separately reported. No claim of fully crossed per-condition directed risk or proven participant disjointness. No changed criterion, independent qualification, generation or synthesis.

The planned expected attended-feature allocation summary was not archived; hierarchical posterior mass alone is not a measured or predicted per-feature gaze allocation. This reporting omission cannot reverse the failed admission.
