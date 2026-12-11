# Execution failure 48880098241 — archived

[Original job](https://github.com/Kommynct/orthography/actions/runs/48880098241/job/150319069276), request commit 87c2830e20cf49b55b11fa148af73767c928df49. All 41 source-only tests passed; all model fits and metrics printed; crossed pure-model parity guard passed. JSON export then raised TypeError (NumPy boolean scalar), so no complete result file archived. This is an execution failure, not a scientific rejection or acceptance.

Log-recovered NLL (full / conditional wrong), original exposed 50 DEV readers only:

| Model | Crossed | Reader only |
|---|---|---|
| pixel | .126727588 / 1.609437912 | .125528706 / 1.609437912 |
| dino | .105529481 / .586684285 | .105502856 / .587518121 |
| credit | .105783955 / .763383259 | .104290722 / .790516127 |
| spatial | .105111427 / .845698120 | .105403340 / .844936358 |
| energy_credit | .096389268 / .567813847 | .091084835 / .544029031 |
| energy_spatial | .097964974 / .574652031 | .091475629 / .549540666 |
| probability_credit | .093565296 / .543001393 | .090169381 / .528701879 |
| probability_spatial | .095808226 / .595112098 | .092246261 / .582867807 |
| energy_pixel | .105529481 / .586684285 | .105502856 / .587518121 |
| energy_permuted | .108635069 / .633750738 | .105502856 / .587518121 |

Corrected output-only scalar conversion (0fd0b04973ca8a76f5a0a17a3ebca4059fd1a7d0) and added serialization regression (09168baa28502a5b939dbf8ac609579278a9525b). Strict nonfinite rejection remains. No changes to protocol, source data, models, fold assignments, parameters, scores, thresholds or acceptance. Fresh explicit one-shot request required. Prior outputs are retained here for parity comparison; full tails, intervals and all decision criteria remain unverified until archive succeeds.
