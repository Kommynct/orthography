# RTNet local correspondence development comparison

No independent qualification. Exact stored noise generation remains unverified. Published-rule membership not certified.

Full results SHA256: 4103f2ec85f7a88249a3a1acd8f5ff46abc0bad82e619c49ab6b0bc05b51b628


## published_zero_exclusions

| Model | NLL | Wrong NLL | Brier | Recall | Worst pair error | Max pair error |
|---|---:|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.037083 | 0.112500 |
| deformation_exemplar/factorial | 1.121208 | 1.817547 | 0.478761 | 0.300 | 0.126887 | 0.126887 |
| local_full/factorial | 1.122435 | 1.820378 | 0.477699 | 0.400 | 0.125332 | 0.125332 |
| local_mean/factorial | 1.122670 | 1.821004 | 0.477706 | 0.400 | 0.125759 | 0.125759 |
| local_mask_mixture/factorial | 1.122435 | 1.820378 | 0.477699 | 0.400 | 0.125333 | 0.125333 |
| permuted_local/factorial | 2.081282 | 1.943596 | 0.875493 | 0.400 | 0.032062 | 0.113796 |
| multiscale_centroid/factorial | 1.440025 | 1.993036 | 0.623520 | 0.300 | 0.118690 | 0.118690 |
| multiscale_ridge/factorial | 1.470859 | 2.041824 | 0.637203 | 0.100 | 0.116958 | 0.116958 |

Fixed lead success: False

## literal_preregistered_thresholds

| Model | NLL | Wrong NLL | Brier | Recall | Worst pair error | Max pair error |
|---|---:|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.028801 | 0.112573 |
| deformation_exemplar/factorial | 1.084053 | 1.804423 | 0.462608 | 0.300 | 0.120515 | 0.120515 |
| local_full/factorial | 1.085464 | 1.808336 | 0.461483 | 0.400 | 0.118944 | 0.118944 |
| local_mean/factorial | 1.085694 | 1.808960 | 0.461490 | 0.400 | 0.119371 | 0.119371 |
| local_mask_mixture/factorial | 1.085465 | 1.808336 | 0.461483 | 0.400 | 0.118944 | 0.118944 |
| permuted_local/factorial | 2.081235 | 1.943304 | 0.875482 | 0.400 | 0.023649 | 0.114714 |
| multiscale_centroid/factorial | 1.415448 | 1.992268 | 0.613140 | 0.300 | 0.112069 | 0.112069 |
| multiscale_ridge/factorial | 1.447564 | 2.044491 | 0.627584 | 0.100 | 0.110362 | 0.111014 |

Fixed lead success: False
