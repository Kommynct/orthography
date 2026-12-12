# Yeon/Rahnev Experiment 3 — conditional decision evidence

30000 first choices, 5095 conditional second choices; 10 held-reader folds.
Full SHA256: 48c702a388d907e451ebc0e25aed7d53489ccf2b89c86f7c6fc2a739d004052b

| Model | Conditional second NLL | Wrong NLL | Brier | Max pair error | Accuracy |
|---|---:|---:|---:|---:|---:|
| summary_random | 1.609438 | 1.386294 | 0.800000 | 0.089474 | 0.200000 |
| summary_strategic | 1.590550 | 1.386294 | 0.792127 | 0.072055 | 0.333333 |
| fresh_gaussian_draw | 1.786034 | 1.440060 | 0.894169 | 0.159543 | 0.541397 |
| restricted_first_probability | 1.800747 | 1.442870 | 0.901470 | 0.161761 | 0.552820 |
| empirical_conditional | 1.506490 | 1.307317 | 0.752237 | 0.003210 | 0.287799 |
| retained_rank | 1.668523 | 1.422541 | 0.831457 | 0.125264 | 0.437294 |
| noisy_retained_rank | 1.596885 | 1.399579 | 0.793889 | 0.072788 | 0.277769 |
| noisy_rank_independent_qmc | 1.596600 | 1.398336 | 0.793910 | 0.069399 | 0.278932 |
| retrieval_mixture | 1.587760 | 1.386294 | 0.790572 | 0.071634 | 0.290882 |

Observed second accuracy: 0.295725.
Fixed lead success: False

Task-specific evidence only. No transfer to RTNet or alphabet synthesis.
