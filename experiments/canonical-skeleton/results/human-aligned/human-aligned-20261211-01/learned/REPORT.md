# Learned human ambiguity representation — development only

Same eligible source and fixed architecture; labels, physical approximation and auxiliary uncertainty ablations. No independent qualification.

Full SHA256: d915cbfd4fb12adccc46ffc7dd7a6cf3561fe8525a3de972ace7209064d0c482

## Held Soft-digits original images

| Model | Composition CE | Brier | Max ambiguity error | Reject MSE |
|---|---:|---:|---:|---:|
| hard_noise | 1.178430 | 0.332836 | 0.094073 | 0.004869 |
| mode_noise | 1.163249 | 0.331224 | 0.093687 | 0.005300 |
| soft_noise | 0.993924 | 0.293070 | 0.096753 | 0.004799 |
| soft_equal_noise | 0.989552 | 0.292249 | 0.098010 | 0.004779 |
| soft_clean | 1.024362 | 0.298793 | 0.090882 | 0.005551 |
| soft_uncertainty_noise | 0.987662 | 0.289195 | 0.100602 | 0.004951 |

## published_zero_exclusions

| Model | Full NLL | Wrong NLL | Brier | Recall | Max pair error |
|---|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.112500 |
| deformation_exemplar/factorial | 1.121208 | 1.817547 | 0.478761 | 0.300 | 0.126887 |
| deformation_bias/factorial | 1.109775 | 1.806915 | 0.473134 | 0.400 | 0.111125 |
| density_14_bias/factorial | 1.136058 | 1.839340 | 0.485295 | 0.400 | 0.101049 |
| density_7_bias/factorial | 1.242076 | 1.913216 | 0.539835 | 0.500 | 0.090510 |
| matched_original_density14_bias/factorial | 1.214734 | 1.863289 | 0.529484 | 0.600 | 0.081558 |
| soft_weighted_density14_bias/factorial | 1.287195 | 1.911351 | 0.547001 | 0.400 | 0.068798 |
| hard_noise_mlp_bias/factorial | 1.397683 | 2.010460 | 0.609797 | 0.200 | 0.093032 |
| mode_noise_mlp_bias/factorial | 1.397966 | 2.014810 | 0.611018 | 0.200 | 0.090419 |
| soft_noise_mlp_bias/factorial | 1.390198 | 1.988384 | 0.605018 | 0.300 | 0.077066 |
| soft_equal_noise_mlp_bias/factorial | 1.389750 | 1.985336 | 0.604624 | 0.300 | 0.077131 |
| soft_clean_mlp_bias/factorial | 1.496893 | 2.031417 | 0.652037 | 0.400 | 0.105828 |
| soft_uncertainty_noise_mlp_bias/factorial | 1.395593 | 1.995126 | 0.609638 | 0.400 | 0.085599 |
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
| soft_weighted_density14_bias/factorial | 1.258656 | 1.908265 | 0.533921 | 0.400 | 0.064871 |
| hard_noise_mlp_bias/factorial | 1.372441 | 2.012983 | 0.599236 | 0.300 | 0.092564 |
| mode_noise_mlp_bias/factorial | 1.372638 | 2.017114 | 0.600579 | 0.300 | 0.092499 |
| soft_noise_mlp_bias/factorial | 1.365702 | 1.990808 | 0.594736 | 0.200 | 0.077816 |
| soft_equal_noise_mlp_bias/factorial | 1.365350 | 1.987668 | 0.594333 | 0.200 | 0.077399 |
| soft_clean_mlp_bias/factorial | 1.476297 | 2.036108 | 0.643470 | 0.400 | 0.106580 |
| soft_uncertainty_noise_mlp_bias/factorial | 1.371200 | 1.998415 | 0.599463 | 0.300 | 0.086164 |
| multiscale_centroid/factorial | 1.415448 | 1.992268 | 0.613140 | 0.300 | 0.112069 |
| multiscale_ridge/factorial | 1.447564 | 2.044491 | 0.627584 | 0.100 | 0.111014 |

Fixed lead success: False
