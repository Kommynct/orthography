# RTNet covariance: exact archived-control diagnostic

Original full replay failed. No original protocol admission, independent qualification or synthesis.
Historical control point metrics are taken from the pinned archive; paired intervals only against replay-verified deformation.

Result SHA256: 8958d568957d0dbfc8bd7f5cd089a541b0173786074ab451bb0573a19c591485

Reference parity published_zero_exclusions: True; max delta 1.45716771982e-16.
Reference parity literal_preregistered_thresholds: True; max delta 9.02056207508e-17.

## published_zero_exclusions

| Model | Source | Full NLL | Wrong NLL | Brier | Severe recall | Worst error | Max error |
|---|---|---:|---:|---:|---:|---:|---:|
| deformation_exemplar/factorial | archived | 1.121208 | 1.817547 | 0.478761 | 0.300 | 0.126887 | 0.126887 |
| deformation_bias/factorial | archived | 1.109775 | 1.806915 | 0.473134 | 0.400 | 0.111125 | 0.111125 |
| density_14_bias/factorial | archived | 1.136058 | 1.839340 | 0.485295 | 0.400 | 0.101049 | 0.101049 |
| density_7_bias/factorial | archived | 1.242076 | 1.913216 | 0.539835 | 0.500 | 0.090510 | 0.090510 |
| multiscale_centroid/factorial | archived | 1.440025 | 1.993036 | 0.623520 | 0.300 | 0.118690 | 0.118690 |
| multiscale_ridge/factorial | archived | 1.470859 | 2.041824 | 0.637203 | 0.100 | 0.116958 | 0.116958 |
| cov_class_bias/factorial | new | 1.143285 | 1.844155 | 0.487609 | 0.400 | 0.122842 | 0.122842 |
| cov_shared_bias/factorial | new | 1.354196 | 1.984064 | 0.582614 | 0.400 | 0.119386 | 0.119386 |
| cov_class_trace_bias/factorial | new | 1.403874 | 1.963895 | 0.607873 | 0.400 | 0.118273 | 0.118273 |
| cov_isotropic_bias/factorial | new | 1.405966 | 1.968451 | 0.608784 | 0.400 | 0.114704 | 0.114704 |
| cov_mismatched_bias/factorial | new | 1.858928 | 1.980386 | 0.816943 | 0.300 | 0.068042 | 0.256171 |
| cov_class/factorial | new | 1.141892 | 1.839662 | 0.487293 | 0.400 | 0.129278 | 0.129278 |

All unchanged development comparisons pass: False


## literal_preregistered_thresholds

| Model | Source | Full NLL | Wrong NLL | Brier | Severe recall | Worst error | Max error |
|---|---|---:|---:|---:|---:|---:|---:|
| deformation_exemplar/factorial | archived | 1.084053 | 1.804423 | 0.462608 | 0.300 | 0.120515 | 0.120515 |
| deformation_bias/factorial | archived | 1.073507 | 1.796444 | 0.457082 | 0.400 | 0.107720 | 0.107720 |
| density_14_bias/factorial | archived | 1.100401 | 1.830276 | 0.469623 | 0.400 | 0.097205 | 0.097205 |
| density_7_bias/factorial | archived | 1.211013 | 1.911148 | 0.526493 | 0.500 | 0.087167 | 0.087167 |
| multiscale_centroid/factorial | archived | 1.415448 | 1.992268 | 0.613140 | 0.300 | 0.112069 | 0.112069 |
| multiscale_ridge/factorial | archived | 1.447564 | 2.044491 | 0.627584 | 0.100 | 0.110362 | 0.111014 |
| cov_class_bias/factorial | new | 1.108834 | 1.837115 | 0.472392 | 0.400 | 0.117723 | 0.117723 |
| cov_shared_bias/factorial | new | 1.326754 | 1.983526 | 0.570835 | 0.400 | 0.114257 | 0.114257 |
| cov_class_trace_bias/factorial | new | 1.378115 | 1.960587 | 0.596952 | 0.400 | 0.112762 | 0.112762 |
| cov_isotropic_bias/factorial | new | 1.380309 | 1.965900 | 0.597946 | 0.400 | 0.109379 | 0.109379 |
| cov_mismatched_bias/factorial | new | 1.852866 | 1.984610 | 0.815705 | 0.300 | 0.063050 | 0.259576 |
| cov_class/factorial | new | 1.106501 | 1.830384 | 0.471881 | 0.400 | 0.122818 | 0.122818 |

All unchanged development comparisons pass: False


Reference replay passed: True
Diagnostic comparisons all pass: False
Original full-replay admission: False. Independent qualification: False.
