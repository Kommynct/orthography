# Frozen Greeble cross-source sensory transfer — complete

[Run 48973517270](https://github.com/Kommynct/orthography/actions/runs/48973517270), scorer 590454fccd72b62628015ab9186c26a794aa5751, request 9c16e33bf1c228094687f22951326d97a4938d67, archive 30c2a23a8760f18f7f1c47db34b4ad647433e7b4, [metrics](metrics.json) blob a9881d0458e031e3c848c7c09078a2b8c64f6c30. [Frozen protocol](../../../GREEBLE_TRANSFER_PROTOCOL.md). Original [prescore archive](../../greeble-prescore/greeble-prescore-20261212-01/prescore.json) blob 1f344947c02078e975e876d0d41913304352a176; all six distance hashes and complete original proof match. No sensory retraining, no parameter selection on Greeble outcomes. Four regression tests; all 15 crossed folds, 21 groups, 2520 opportunities, 1767 actual wrong, 0 omitted, 536 out-of-name-set other responses. Stored correctness agrees on all parsed records. All naming outcomes DEVELOPMENT EXPOSED as previously declared; no protected outcomes read, independent qualification false. 

| Model | Full NLL | Wrong NLL | Brier | Absolute wrong bias | Named max error | Named severe recall | Unique max error | Unique severe recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| learned | 2.344667 | 2.370620 | 0.880252 | 0.158406 | 0.282779 | 0.379310 | 0.282779 | 0.666667 |
| shuffled | 2.395832 | 2.426906 | 0.886364 | 0.167976 | 0.310471 | 0.344828 | 0.310471 | 0.666667 |
| equal | 2.329014 | 2.363040 | 0.878140 | 0.152319 | 0.279558 | 0.379310 | 0.279558 | 0.666667 |
| optical | 2.314148 | 2.355135 | 0.873780 | 0.144507 | 0.273661 | 0.379310 | 0.273661 | 0.666667 |
| exact | 2.360706 | 2.491919 | 0.865214 | 0.010464 | 0.409030 | 0.172414 | 0.409030 | 0.000000 |
| constant | 2.667892 | 2.510573 | 0.930381 | 0.239400 | 0.393941 | 0.137931 | 0.393941 | 0.000000 |

Named tails 286 eligible, 51 with >=5 errors, 29 severe; unique tails 56 eligible, seven with >=5 errors, six severe. Observed wrong probability .701190; learned .859597, optical .845698, equal .853510, exact .711654. Other category includes all out-of-name-set key choices, not just the three nonstandard printable tokens. No invented individual identities. 

| Comparator | Full delta reader 95% | Full delta target 95% | Wrong delta reader 95% | Wrong delta target 95% | Failed checks | Pass |
|---|---|---|---|---|---|---|
| shuffled | -0.082781, -0.022820 | -0.086145, -0.017067 | -0.097384, -0.015980 | -0.113632, -0.011260 | none | yes |
| equal | 0.005844, 0.024180 | 0.007531, 0.023307 | -0.002094, 0.017364 | -0.001094, 0.015087 | full_reader, full_target, wrong_reader, wrong_target, absolute_wrong_bias, brier, named_tails_max_error, unique_tails_max_error | no |
| optical | 0.018826, 0.042022 | 0.019548, 0.043189 | 0.006746, 0.023660 | 0.003418, 0.026291 | full_reader, full_target, wrong_reader, wrong_target, absolute_wrong_bias, brier, named_tails_max_error, unique_tails_max_error | no |
| exact | -0.142485, 0.101022 | -0.133538, 0.101435 | -0.301400, 0.047862 | -0.214114, -0.030788 | full_reader, full_target, wrong_reader, absolute_wrong_bias, brier | no |
| constant | -0.485757, -0.138881 | -0.418323, -0.242218 | -0.301855, 0.033807 | -0.225158, -0.056163 | wrong_reader | no |

**Lead admission FAIL.** Sorting supervision improves over shuffled supervision in both NLLs and directed errors; passes all ten checks against shuffled. However equal and optical beat learned in full NLL, Brier, absolute wrong bias and maximum directed error; optical also significantly better conditional wrong NLL in both bootstraps. Unique severe recall tied at 4/6 across the graded metrics. Exact-match control much better absolute wrong bias and Brier but worse directed tails. These data cannot distinguish sensory failure from name-retrieval/key mapping effects. No global observer admission or independent witness. Greeble original family already exposed; open keyboard, shared initials, uncontrolled training and physical parity. No posthoc fitting or retry. No diagnostic alphabet justified by this result; preserve Phase186, seals/reserves, negatives, original observer and inventory.

Next: certify new public source schemas and stimulus linkage (Jacoby gt724, Ong j4qev; Janini 8s3vy is auxiliary). Need truly independent learned visual multiway source and stronger transferable representation; no more tuning to VCS/Greeble held folds.
