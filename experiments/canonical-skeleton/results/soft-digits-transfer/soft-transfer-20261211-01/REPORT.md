# Soft-digits sensory ambiguity transfer — development only

Source annotations are aggregate normalized judgments, not RTNet choices. No independent qualification.

Original train rows: 2407; unique images: 2407.

Full results SHA256: 74f51ad83e15d0e914012a152e8e0fba7f62c7e924ebfac67d23cdd358637402

## Held-image clean judgment prediction

| Model | Compositional CE | Brier | Max ambiguity error | Rejection MSE |
|---|---:|---:|---:|---:|
| original | 1.042697 | 0.295986 | 0.240571 | 0.004871 |
| majority | 1.012905 | 0.294859 | 0.229486 | 0.004544 |
| weighted | 0.960182 | 0.296649 | 0.228285 | 0.004291 |
| equal | 0.961208 | 0.297224 | 0.228951 | 0.004291 |

## published_zero_exclusions

| Model | Full NLL | Wrong NLL | Brier | Recall | Max pair error |
|---|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.112500 |
| deformation_exemplar/factorial | 1.121208 | 1.817547 | 0.478761 | 0.300 | 0.126887 |
| deformation_bias/factorial | 1.109775 | 1.806915 | 0.473134 | 0.400 | 0.111125 |
| density_14_bias/factorial | 1.136058 | 1.839340 | 0.485295 | 0.400 | 0.101049 |
| density_7_bias/factorial | 1.242076 | 1.913216 | 0.539835 | 0.500 | 0.090510 |
| matched_original_density14_bias/factorial | 1.214734 | 1.863289 | 0.529484 | 0.600 | 0.081558 |
| matched_majority_density14_bias/factorial | 1.225792 | 1.869929 | 0.532658 | 0.500 | 0.079931 |
| soft_weighted_density14_bias/factorial | 1.287195 | 1.911351 | 0.547001 | 0.400 | 0.068798 |
| soft_equal_density14_bias/factorial | 1.287444 | 1.911605 | 0.547077 | 0.400 | 0.067761 |
| multiscale_centroid/factorial | 1.440025 | 1.993036 | 0.623520 | 0.300 | 0.118690 |
| multiscale_ridge/factorial | 1.470859 | 2.041824 | 0.637203 | 0.100 | 0.116958 |

Fixed lead success: False

## literal_preregistered_thresholds

| Model | Full NLL | Wrong NLL | Brier | Recall | Max pair error |
|---|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.112573 |
| deformation_exemplar/factorial | 1.084053 | 1.804423 | 0.462608 | 0.300 | 0.120515 |
| deformation_bias/factorial | 1.073507 | 1.796444 | 0.457082 | 0.400 | 0.107720 |
| density_14_bias/factorial | 1.100401 | 1.830276 | 0.469623 | 0.400 | 0.097205 |
| density_7_bias/factorial | 1.211013 | 1.911148 | 0.526493 | 0.500 | 0.087167 |
| matched_original_density14_bias/factorial | 1.181937 | 1.854561 | 0.515565 | 0.600 | 0.081230 |
| matched_majority_density14_bias/factorial | 1.193880 | 1.861145 | 0.519116 | 0.500 | 0.079648 |
| soft_weighted_density14_bias/factorial | 1.258656 | 1.908265 | 0.533921 | 0.400 | 0.064871 |
| soft_equal_density14_bias/factorial | 1.258931 | 1.908502 | 0.534009 | 0.400 | 0.064086 |
| multiscale_centroid/factorial | 1.415448 | 1.992268 | 0.613140 | 0.300 | 0.112069 |
| multiscale_ridge/factorial | 1.447564 | 2.044491 | 0.627584 | 0.100 | 0.111014 |

Fixed lead success: False
