# Ngiam E4 — frozen whole-report shape binding comparison

DEVELOPMENT EXPOSED; neither lead admitted. [Run 48960678056](https://github.com/Kommynct/orthography/actions/runs/48960678056), frozen protocol 9156c9ce2b24fd0e4d72f7f2fc5e1421dafc1f27, result archive 7a48af7698dceffacbdb9de1cf4c95842a899f34, binding.json blob 003a5dafdf979f7e5ea1959a91a8e3fd80e7908f. [Full results](binding.json); [protocol](../../../NGIAM_BINDING_PROTOCOL.md).

30 reader groups, 180 source files, 150 trials/file, 27000 total, 18000 shape-bearing trials, 108000 shape reports, 53685 wrong (49.7083%), eight genuine alternatives, all 56 directed pairs. Exact 8 shape and 8 outline assets; fixed circular response arrangement, response-order permutation inverted to rank. Source-only audits corrected file grammar and nominal count before outcome access. 20 crossed reader/target folds per evaluation; held target identities are not held complete families. Nominal display geometry is not certified physical parity.

## Rank-conditioned

| Model | Full NLL | Wrong NLL | Brier | Absolute bias | Max directed error | Max condition error | Max crossed pair error | Severe recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| task | 1.436812 | 1.917429 | 0.602550 | 0.000303 | 0.020683 | 0.001045 | 0.052425 | 0.333333 |
| wheel | 1.437031 | 1.917865 | 0.602591 | 0.000304 | 0.021960 | 0.001040 | 0.051881 | 0.333333 |
| geometry | 1.437032 | 1.917866 | 0.602591 | 0.000303 | 0.021962 | 0.001041 | 0.051879 | 0.333333 |
| position | 1.428803 | 1.901120 | 0.600929 | 0.000302 | 0.022029 | 0.001039 | 0.052466 | 0.333333 |
| joint | 1.428803 | 1.901121 | 0.600929 | 0.000300 | 0.022029 | 0.001036 | 0.052466 | 0.333333 |
| joint_shuffled_geometry | 1.428956 | 1.900827 | 0.601087 | 0.000261 | 0.020181 | 0.000912 | 0.050346 | 0.333333 |
| joint_shuffled_position | 1.437043 | 1.917889 | 0.602593 | 0.000303 | 0.021959 | 0.001043 | 0.051883 | 0.333333 |
| retrieval | 1.449317 | 1.943897 | 0.605234 | 0.002126 | 0.021170 | 0.007207 | 0.052419 | 0.000000 |
| retrieval_uniform | 1.451978 | 1.949259 | 0.605834 | 0.002040 | 0.021265 | 0.007241 | 0.052447 | 0.000000 |
| retrieval_shuffled_geometry | 1.448828 | 1.941124 | 0.605420 | 0.000386 | 0.019264 | 0.003012 | 0.050508 | 0.333333 |
| retrieval_shuffled_position | 1.451978 | 1.949261 | 0.605834 | 0.002036 | 0.021265 | 0.007232 | 0.052447 | 0.000000 |

| Lead vs comparator | Full NLL delta 95% CI | Wrong NLL delta 95% CI | Failed checks | Admitted |
|---|---|---|---|---|
| joint | 0.013833, 0.027094 | 0.028293, 0.057333 | full, wrong, recall, max_condition_error, absolute_bias | no |
| wheel | 0.008803, 0.015792 | 0.019015, 0.033841 | full, wrong, recall, max_condition_error, max_crossed_pair_error, absolute_bias | no |
| retrieval_uniform | -0.004088, -0.000930 | -0.008518, -0.001811 | absolute_bias | no |
| retrieval_shuffled_geometry | -0.000242, 0.001140 | 0.000715, 0.004710 | full, wrong, recall, max_pair_error, max_condition_error, max_crossed_pair_error, absolute_bias | no |
| retrieval_shuffled_position | -0.004086, -0.000934 | -0.008516, -0.001819 | absolute_bias | no |

Overall lead admitted: false.

## Rank-free

| Model | Full NLL | Wrong NLL | Brier | Absolute bias | Max directed error | Max condition error | Max crossed pair error | Severe recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| task | 1.644055 | 1.923825 | 0.707090 | 0.000055 | 0.023613 | 0.000081 | 0.030519 | 0.000000 |
| wheel | 1.644257 | 1.924226 | 0.707121 | 0.000055 | 0.024454 | 0.000083 | 0.030691 | 0.000000 |
| geometry | 1.644257 | 1.924225 | 0.707121 | 0.000054 | 0.024455 | 0.000082 | 0.030691 | 0.000000 |
| position | 1.635986 | 1.907523 | 0.706150 | 0.000055 | 0.024550 | 0.000084 | 0.031029 | 0.000000 |
| joint | 1.635986 | 1.907523 | 0.706150 | 0.000053 | 0.024550 | 0.000083 | 0.031029 | 0.000000 |
| joint_shuffled_geometry | 1.635990 | 1.907395 | 0.706175 | 0.001090 | 0.021857 | 0.001143 | 0.028084 | 0.000000 |
| joint_shuffled_position | 1.644269 | 1.924250 | 0.707123 | 0.000054 | 0.024452 | 0.000084 | 0.030689 | 0.000000 |
| retrieval | 1.654054 | 1.944667 | 0.708413 | 0.003717 | 0.024749 | 0.004400 | 0.031041 | 0.000000 |
| retrieval_uniform | 1.655846 | 1.948259 | 0.708671 | 0.003891 | 0.025252 | 0.004600 | 0.031441 | 0.000000 |
| retrieval_shuffled_geometry | 1.653381 | 1.943627 | 0.708247 | 0.000679 | 0.020585 | 0.000916 | 0.025822 | 0.166667 |
| retrieval_shuffled_position | 1.655845 | 1.948261 | 0.708669 | 0.003886 | 0.025242 | 0.004595 | 0.031430 | 0.000000 |

| Lead vs comparator | Full NLL delta 95% CI | Wrong NLL delta 95% CI | Failed checks | Admitted |
|---|---|---|---|---|
| joint | 0.011431, 0.024845 | 0.023442, 0.051709 | full, wrong, max_pair_error, max_condition_error, max_crossed_pair_error, absolute_bias | no |
| wheel | 0.006685, 0.012987 | 0.014642, 0.027253 | full, wrong, max_pair_error, max_condition_error, max_crossed_pair_error, absolute_bias | no |
| retrieval_uniform | -0.002841, -0.000567 | -0.005833, -0.001102 | none | yes |
| retrieval_shuffled_geometry | -0.000566, 0.002061 | -0.000418, 0.002758 | full, wrong, recall, max_pair_error, max_condition_error, max_crossed_pair_error, absolute_bias | no |
| retrieval_shuffled_position | -0.002839, -0.000566 | -0.005834, -0.001104 | none | yes |

Overall lead admitted: false.

## Interpretation and limits

Direct spatial information improves likelihood over task-only; adding optical distance does not reliably improve over shuffled geometry. Spatial retrieval loses to direct models; the rank-free lead beats uniform retrieval and shuffled position but fails the other three comparisons. Rank-conditioned lead fails all five. No latent-state cognitive interpretation or numeric cross-task transfer is warranted. Report rank is self-selected, not a stimulus-only predictor. This is short-term memory, not independently learned recognition. All interpreted shape responses are development-exposed. No raw rows exported, no protected responses opened, no independent qualification, no acceptance or generator changes. Retire these folds from tuning. Prioritize human-measured sensory geometry and independent learned multiway wrong-identity evidence.
