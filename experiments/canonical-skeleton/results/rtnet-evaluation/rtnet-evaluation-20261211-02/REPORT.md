# RTNet crossed development evaluation — nonqualifying

60 readers, 57600 actual choices, 25 crossed folds. No protected outcomes; synthesis paused.

Full results SHA256: e50ab7eb4b9ce1d3f566e9148c464716e600f68fa1f451a3a1a1dab172cab077

| Model | Full NLL | Wrong NLL | Brier | Top10 recall | Worst pair abs. error | Max pair error |
|---|---:|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.037083 | 0.112500 |
| pixel_centroid/factorial | 1.469239 | 2.003974 | 0.637012 | 0.400 | 0.117425 | 0.117425 |
| multiscale_centroid/factorial | 1.440025 | 1.993036 | 0.623520 | 0.300 | 0.118690 | 0.118690 |
| multiscale_ridge/factorial | 1.470859 | 2.041824 | 0.637203 | 0.100 | 0.116958 | 0.116958 |
| multiscale_kernel/factorial | 1.643706 | 2.043018 | 0.715682 | 0.100 | 0.100342 | 0.250199 |
| multiscale_kernel/common | 1.650228 | 2.058418 | 0.718663 | 0.100 | 0.103280 | 0.255402 |
| multiscale_kernel/interaction | 1.643986 | 2.044345 | 0.716195 | 0.100 | 0.100771 | 0.252233 |
| multiscale_kernel/factorial_no_lapse | 1.656602 | 2.070432 | 0.719064 | 0.100 | 0.090431 | 0.234027 |
| permuted_kernel/factorial | 2.081594 | 1.948045 | 0.875596 | 0.000 | 0.035445 | 0.113140 |

Fixed lead success: False

Primary membership is a published-rule reconstruction, not independently confirmed exact reader membership.
Literal accuracy-threshold sensitivity: 57 readers, 54,720 choices; no cohort chosen based on performance.

| Sensitivity model | Full NLL | Wrong NLL | Brier | Top10 recall | Max pair error |
|---|---:|---:|---:|---:|---:|
| uniform | 2.079442 | 1.945910 | 0.875000 | 0.100 | 0.112573 |
| pixel_centroid/factorial | 1.446137 | 2.004954 | 0.627304 | 0.400 | 0.110746 |
| multiscale_centroid/factorial | 1.415448 | 1.992268 | 0.613140 | 0.300 | 0.112069 |
| multiscale_ridge/factorial | 1.447564 | 2.044491 | 0.627584 | 0.100 | 0.111014 |
| multiscale_kernel/factorial | 1.626292 | 2.045931 | 0.708615 | 0.100 | 0.253398 |
| multiscale_kernel/common | 1.632994 | 2.062777 | 0.711618 | 0.100 | 0.258938 |
| multiscale_kernel/interaction | 1.626402 | 2.047107 | 0.709087 | 0.100 | 0.255423 |
| multiscale_kernel/factorial_no_lapse | 1.639523 | 2.076550 | 0.711917 | 0.100 | 0.237195 |
| permuted_kernel/factorial | 2.081796 | 1.948359 | 0.875653 | 0.100 | 0.113252 |

All fit diagnostics, directed risks and condition results in summary.json/results.json. Familiar digits; no independent qualification.
