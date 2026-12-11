# Yeaton contextual binding — development only

Verified schedule cohort; 395 experiment-local readers, 138200 opportunities, 100 strings.
No exact published cohort or deployed font reconstruction. No protected outcomes; no qualification.

Full result SHA256: f5f06f695c6b9427c97115702176ea4bebdd8b1d3a7f3015b474b8039f752930

| Model | Full NLL | Wrong NLL | Brier | Intrusion obs | Intrusion pred | Max directed error |
|---|---:|---:|---:|---:|---:|---:|
| identity | 1.586893 | 2.814634 | 0.554204 | 0.232496 | 0.096997 | 0.046751 |
| cue_identity | 1.586106 | 2.859412 | 0.547024 | 0.232496 | 0.098525 | 0.055261 |
| simple | 1.410182 | 2.302566 | 0.543930 | 0.232496 | 0.216637 | 0.039491 |
| cue | 1.399652 | 2.316846 | 0.536771 | 0.232496 | 0.219678 | 0.037494 |
| displacement | 1.395649 | 2.409775 | 0.522113 | 0.232496 | 0.216695 | 0.042058 |
| joint | 1.394680 | 2.416119 | 0.520638 | 0.232496 | 0.209228 | 0.051442 |
| far_control | 1.452900 | 2.574917 | 0.528788 | 0.232496 | 0.196314 | 0.037483 |

See results.json for directed risks, folds, fitted parameters, profiles and conditional transfer.
Intrusions are response categories, not proven latent position errors.
