# Representation complementarity — exposed development only

Sable original 50 DEV readers, exact offers; no new outcomes or source-family qualification.

Result SHA256: 18ccfd2b654e6634e69f310c821843943b0c13fc0b2ba1301833b540a8f57f40

Strong complementary lead: False

| Folds | Model | Full NLL | Wrong NLL | Brier | Top10 recall | Worst predicted risk |
|---|---|---:|---:|---:|---:|---:|
| crossed | pixel | 0.126728 | 1.609438 | 0.037875 | 0.000 | 0.003333 |
| crossed | dino | 0.105529 | 0.586684 | 0.042476 | 0.200 | 0.175972 |
| crossed | credit | 0.105784 | 0.763383 | 0.036449 | 0.400 | 0.001750 |
| crossed | spatial | 0.105111 | 0.845698 | 0.036507 | 0.300 | 0.002385 |
| crossed | energy_credit | 0.096389 | 0.567814 | 0.036887 | 0.400 | 0.014278 |
| crossed | energy_spatial | 0.097965 | 0.574652 | 0.037191 | 0.400 | 0.016681 |
| crossed | probability_credit | 0.093565 | 0.543001 | 0.036804 | 0.300 | 0.045004 |
| crossed | probability_spatial | 0.095808 | 0.595112 | 0.037235 | 0.300 | 0.045266 |
| crossed | energy_pixel | 0.105529 | 0.586684 | 0.042476 | 0.200 | 0.175972 |
| crossed | energy_permuted | 0.108635 | 0.633751 | 0.042654 | 0.200 | 0.175972 |
| crossed | uniform | 1.791759 | 1.609438 | 0.833333 | 0.100 | 0.166667 |
| reader | pixel | 0.125529 | 1.609438 | 0.037804 | 0.000 | 0.003333 |
| reader | dino | 0.105503 | 0.587518 | 0.042477 | 0.200 | 0.175972 |
| reader | credit | 0.104291 | 0.790516 | 0.036424 | 0.400 | 0.002349 |
| reader | spatial | 0.105403 | 0.844936 | 0.036508 | 0.300 | 0.002696 |
| reader | energy_credit | 0.091085 | 0.544029 | 0.036328 | 0.600 | 0.045131 |
| reader | energy_spatial | 0.091476 | 0.549541 | 0.036511 | 0.600 | 0.056638 |
| reader | probability_credit | 0.090169 | 0.528702 | 0.035736 | 0.400 | 0.045004 |
| reader | probability_spatial | 0.092246 | 0.582868 | 0.036164 | 0.400 | 0.045266 |
| reader | energy_pixel | 0.105503 | 0.587518 | 0.042477 | 0.200 | 0.175972 |
| reader | energy_permuted | 0.105503 | 0.587518 | 0.042477 | 0.200 | 0.175972 |
| reader | uniform | 1.791759 | 1.609438 | 0.833333 | 0.100 | 0.166667 |

## Actual offered wrong-rival disagreement

| Representation | Stratum | Opportunities | Errors | Risk |
|---|---|---:|---:|---:|
| credit | neither | 12133 | 10 | 0.0008241984669908514 |
| credit | structural_only | 1467 | 3 | 0.002044989775051125 |
| credit | dino_only | 1467 | 1 | 0.0006816632583503749 |
| credit | both | 1933 | 51 | 0.02638385928608381 |
| spatial | neither | 12349 | 11 | 0.0008907603854563123 |
| spatial | structural_only | 1251 | 2 | 0.0015987210231814548 |
| spatial | dino_only | 1251 | 2 | 0.0015987210231814548 |
| spatial | both | 2149 | 50 | 0.023266635644485806 |
| pixel64 | neither | 11502 | 12 | 0.0010432968179447052 |
| pixel64 | structural_only | 2098 | 1 | 0.00047664442326024784 |
| pixel64 | dino_only | 2098 | 21 | 0.010009532888465206 |
| pixel64 | both | 1302 | 31 | 0.023809523809523808 |

All fits, directed pairs, calibration and reader intervals in results.json. No claim about internal DINO features, independent validation or synthesis.
