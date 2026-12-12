# HOBJ frozen one-shot ideal-feedback learning comparison

## Completed frozen evaluation

[Run 49023672362](https://github.com/Kommynct/orthography/actions/runs/49023672362), archive 292a3333a23a1944694db18f1c41af3fd6b8e2fa, results blob 7f99e2b67b91009f11068373d0bfc253931995cc, SHA256 6c7edb3fa7a66ee777e4ab207760f06184d8d416cc1a759990e394a5bca773b6. Nine tests passed. Four prediction NPZ hashes agree with runner logs. All 50940 recorded trials: 42666 correct non-timeout, 8218 wrong non-timeout, 56 timeout with perf=false, no empty recorded fields. State combinations preserved exactly. All one-shot evaluation outcomes DEVELOPMENT EXPOSED; retire. Highvar outcomes remain unopened; shared source and 9 overlapping worker tokens preclude treating highvar as independent. Lead DINOv2 all-prior mean passes frozen likelihood superiority vs 9/12 comparators (prior, trial, history, five optical variants, DINOv2 all-prior nearest), but not static oracle or original support mean/nearest. No comparator passes full admission: every joint marginal bias noninferiority check fails. Lead all-trial observed/predicted non-timeout wrong .161327/.162108 (absolute bias .000781); generalization .205487/.206425 (bias .000938), max supported pair deviation .124011. Support/catch/generalization separated. Idealized prior correct-class knowledge and task design do not establish human feedback uptake or memory. Distinct tokens not certified distinct humans. Binary learning and exact stimulus generalization, not multiway learned identity errors. No independent qualification. No tuning on exposed folds, no protected data or highvar responses.

| Model | Overall joint NLL | Generalization joint NLL | Generalization wrong NLL | Generalization max pair wrong error |
|---|---:|---:|---:|---:|
| prior | 0.453087 | 0.527884 | 0.518406 | 0.170223 |
| trial | 0.426513 | 0.524504 | 0.514208 | 0.130546 |
| history | 0.425855 | 0.524806 | 0.514375 | 0.129912 |
| optical_oracle_margin | 0.423793 | 0.520151 | 0.509598 | 0.126067 |
| optical_support_mean_margin | 0.423688 | 0.520090 | 0.509550 | 0.125696 |
| optical_all_prior_mean_margin | 0.423677 | 0.520377 | 0.509896 | 0.125183 |
| optical_support_nearest_margin | 0.423688 | 0.520089 | 0.509550 | 0.125696 |
| optical_all_prior_nearest_margin | 0.424032 | 0.520899 | 0.510498 | 0.125068 |
| dinov2_oracle_margin | 0.410704 | 0.489258 | 0.478496 | 0.124934 |
| dinov2_support_mean_margin | 0.410947 | 0.488700 | 0.477995 | 0.124731 |
| dinov2_all_prior_mean_margin | 0.411367 | 0.489945 | 0.479338 | 0.124011 |
| dinov2_support_nearest_margin | 0.410947 | 0.488700 | 0.477995 | 0.124731 |
| dinov2_all_prior_nearest_margin | 0.415661 | 0.501360 | 0.490843 | 0.122944 |

## Interpretation

The frozen all-prior lead significantly improves overall and generalization full/wrong-event likelihood against nonvisual and optical controls by both worker-token and pair cluster intervals. On generalization, lead vs history full-NLL pair CI [-.041238,-.028489]; against support-mean [.000361,.002127], worse. Simple prior original-exemplar similarity remains competitive with accumulating every transformed exposure. Absolute aggregate calibration is good within this task but does not establish error calibration across unseen source families. Max pair deviation remains .124011 on generalization; no promotion of observed best comparator. A new highvar experiment, if warranted, must explicitly preserve same-source dependency and use a frozen pre-outcome protocol; not independent qualification. Next close unresolved Patchwork Exp5 material schemas to seek actual multiway selected responses. No synthesis or acceptance changes.
