# RTNet clean-prior development comparison

No independent qualification. Exact stored noise generation remains unverified. Published-rule membership not certified.

Full results SHA256: 827f18918b6e6413fba83513f0459bc1bcf5ead65198906c0177ba646a3645a6


## published_zero_exclusions

| Model | NLL | Wrong NLL | Brier | Recall | Worst pair error | Max pair error |
|---|---:|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.037083 | 0.112500 |
| clean_centroid/factorial | 1.541041 | 2.073647 | 0.668030 | 0.200 | 0.120146 | 0.241772 |
| clean_exemplar/factorial | 1.178211 | 1.857822 | 0.505454 | 0.300 | 0.133694 | 0.133694 |
| recovered_exemplar/factorial | 1.168517 | 1.856954 | 0.500295 | 0.300 | 0.133316 | 0.133316 |
| deformation_exemplar/factorial | 1.121208 | 1.817547 | 0.478761 | 0.300 | 0.126887 | 0.126887 |
| clean_ridge/factorial | 1.503404 | 2.048662 | 0.643417 | 0.100 | 0.109921 | 0.143183 |
| noise_ridge/factorial | 1.446715 | 2.010092 | 0.620847 | 0.300 | 0.121962 | 0.121962 |
| noise_structural_ridge/factorial | 1.354257 | 1.958781 | 0.579810 | 0.300 | 0.125845 | 0.125845 |
| permuted_structural/factorial | 2.080589 | 1.946075 | 0.875297 | 0.200 | 0.037170 | 0.112008 |
| multiscale_centroid/factorial | 1.440025 | 1.993036 | 0.623520 | 0.300 | 0.118690 | 0.118690 |
| multiscale_ridge/factorial | 1.470859 | 2.041824 | 0.637203 | 0.100 | 0.116958 | 0.116958 |

Fixed lead success: False

## literal_preregistered_thresholds

| Model | NLL | Wrong NLL | Brier | Recall | Worst pair error | Max pair error |
|---|---:|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.028801 | 0.112573 |
| clean_centroid/factorial | 1.519669 | 2.075812 | 0.659598 | 0.200 | 0.113487 | 0.244898 |
| clean_exemplar/factorial | 1.143391 | 1.847952 | 0.490365 | 0.300 | 0.127240 | 0.127240 |
| recovered_exemplar/factorial | 1.133201 | 1.847167 | 0.484929 | 0.300 | 0.126866 | 0.126866 |
| deformation_exemplar/factorial | 1.084053 | 1.804423 | 0.462608 | 0.300 | 0.120515 | 0.120515 |
| clean_ridge/factorial | 1.480992 | 2.051329 | 0.633812 | 0.100 | 0.103233 | 0.144223 |
| noise_ridge/factorial | 1.422301 | 2.010774 | 0.610497 | 0.300 | 0.115410 | 0.115410 |
| noise_structural_ridge/factorial | 1.325931 | 1.955976 | 0.567644 | 0.300 | 0.119380 | 0.119380 |
| permuted_structural/factorial | 2.080599 | 1.946054 | 0.875299 | 0.200 | 0.028886 | 0.112481 |
| multiscale_centroid/factorial | 1.415448 | 1.992268 | 0.613140 | 0.300 | 0.112069 | 0.112069 |
| multiscale_ridge/factorial | 1.447564 | 2.044491 | 0.627584 | 0.100 | 0.110362 | 0.111014 |

Fixed lead success: False
