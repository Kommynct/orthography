# AttentionMNIST conditional partial-feature evidence

Development only. Letter families separate; digits not decoded; no reader identifiers. Final retained rows conditional on target membership.

Full SHA256: 144d9d3cc8ac2afbaca6d1670636c2bef353fa465d5c31f0c9bf30309d97e73a

## EMNIST_UPPERCASE

390 images, 4431 retained sequences, 53172 glimpses.
| Model | Set NLL | Wrong-member Brier | Max wrong-member risk error |
|---|---:|---:|---:|
| history | 1.202870 | 0.009430 | 0.027885 |
| centroid | 1.001589 | 0.008987 | 0.043903 |
| exemplar | 0.994661 | 0.008990 | 0.042751 |
| exemplar_feedback | 0.971180 | 0.008921 | 0.040986 |

Fixed lead success: False

## EMNIST_LOWERCASE

390 images, 4315 retained sequences, 51780 glimpses.
| Model | Set NLL | Wrong-member Brier | Max wrong-member risk error |
|---|---:|---:|---:|
| history | 1.266783 | 0.010192 | 0.018673 |
| centroid | 1.135527 | 0.009987 | 0.045048 |
| exemplar | 1.127409 | 0.009989 | 0.046887 |
| exemplar_feedback | 1.116580 | 0.009993 | 0.045526 |

Fixed lead success: False
