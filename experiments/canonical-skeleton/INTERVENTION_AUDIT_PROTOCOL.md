# Phase198 — intervention effect audit (retrospective, no fitting)

Source commit 60cc23ca373e9204446608305a2d3977fdd67402. Read only the following already interpreted aggregate files and source geometry, all verified against Git blob pins before analysis. Both ledgers govern access. No participant-level records, raw acquisition, new outcomes, protected/retired raw payloads, fit, synthesis or admission.

- `history/DATA.md` — `734cdfc87e8d574282c2fe02c2ef019463e054f4`
- `history/DATA-ARCHIVE-20261213-PRESCORE.md` — `5fdbb2b9a4aca4433056507c3d22ab65e5b2b5bc`
- `phase121/vbt_br_day1.json` — `ac330f41a320c8edda28677a2c7d8ca7969f4dc9`
- `phase121/vbt_br_day2.json` — `4482bde8157c07a089d309a2ede1f3d7ee6693d0`
- `phase121/vbt_br_day3.json` — `21b6bc7c19e34a93bce450e76b28555bd7139a6c`
- `phase121/vbt_br_day4.json` — `d911e820e3910429b7dae7eb2048a2919af8c338`
- `phase121/vbt_cb_day1.json` — `cc201fedafd4b1c6b4c68d37af323e0eab44dccc`
- `phase121/vbt_cb_day2.json` — `fed77e00cf9fefaec5591b7c907b3d49da7d7c3d`
- `phase121/vbt_cb_day3.json` — `4ebf0b51a001887329ef68680d7efb85e3a755cc`
- `phase121/vbt_cb_day4.json` — `ab9571fe0fb66f8dff3540c21dbd93a2bac00ff0`
- `phase122/visual_matrices.json` — `176a9e2979e16b373b6ca173fdf4d533c84deed2`
- `phase126/evaluation_summary.csv` — `98000b8d25bb93dea231e6f8a4ed42898f69b7bb`
- `phase127/evaluation_summary.csv` — `74100fa8edfbbcdd343bc517152075b6034f8632`
- `experiments/canonical-skeleton/results/wse-context/wse-context-20261212-01/context.json` — `1afc0bcb685e4d0384d81cb9c9de8890417b5d5a`
- `experiments/canonical-skeleton/results/rtnet-density/rtnet-density-20261211-01/results.json` — `a2298b1469c35ddfcd61fd91bad9579ce54a96a2`

## Frozen comparisons

1. **Geometry intervention, VBT:** connected Braille vs visual Braille, same day and lexical block, separate reader cohorts and retained reader-only (primary) / joint reader-item-length-extrapolation (secondary) splits. Author-filtered, coarsened six-second transcription, short training, unequal retained counts; not paired participants, isolated identity or fluent reading. Compare differences in exact word report, any dot and length mismatch (connected minus dotted), plus single dot reported separately. All four original models fitted separately by script/day are compared with actual differences. Verify matched support, within-block rate/count parity and aggregate coverage (1348/258); compute macro block contrast sign, absolute difference error vs zero-effect prediction, report every contrast. Script-conditioned predictions are descriptive transfer within known designs, not prospective predictions of the geometry intervention. Compare day 4 minus day 1 on common novel/pseudo blocks separately for each script, as a learning/session association, not a causal learning asymptote. For actual geometry, compare all four already jointly scaled Phase122 distance metrics between the complete 26-letter inventories: minimum pair distance, median nearest rival, median all-pair. Record direction and agreement/disagreement. No map from these numbers to human report probability, no fit or model selection. Geometry and arm effects coexist but shape components, training, language, reader cohort, size, and context are not separately identified.
2. **Spacing/context, WSE:** 25 admitted parent groups, 5278 recorded trials. Reconstruct archived empirical condition × spacing × side cells. Compare 0.4 minus 0.2 and all three adjacent increments separately by word/nonword and side. Report empirical effects only: original predicted values were retained at condition level, not spacing/side, so prediction agreement for spacing is **unavailable**. Compare archived predictions for word vs prescribed nonword, single vs each contextual condition; report those as confounded task-context effects, not causal geometric spacing/lexical effect. Verify totals, reject count, model condition parity. No fitting.
3. **Coupled size/spacing/eccentricity, Sloan:** Phase126 each of two sessions and Phase127 same/held-target strata, 5 vs 10deg. Error risk difference, every archived comparator, same readers repeated within study, overlapping source not replication. Size and spacing coupled, physical flanker identities absent; no spacing-only inference. No post-hoc winner.
4. **External perturbation and policy, RTNet:** both overlapping fixed cohorts, every archived model. Noise 1 minus 0 at each fixed speed policy, speed 1 minus 0 at each fixed noise level. Verify condition key by observed n/error and source sample summary, match same 56 directed pairs and opportunities. Report signed aggregate error-risk effects and directed absolute-risk changes; per-pair macro sign agreement among nonzero observed changes and MAE vs zero-effect, support counts, largest observed absolute effect and largest residual; no arbitrary significance thresholds or pooling. Noise is a visibility perturbation, not glyph redesign; speed is policy, not geometry. Physical transformation uncertain. No new fits, no original lead promotion.

## Interpretation and numerical checks

All contrasts are treatment minus comparison; sign agreements exclude exact-zero observed changes; zero prediction earns no nonzero direction agreement. MAE in probability units, zero-effect baseline for magnitude, no pooled score, significance claims, or selection of a winner using these exposed results. Preserve groups/conditions and uncertainty: aggregate artifacts do not carry matched reader/block/pair resampling information. No trial/binomial CI or pseudoreplication; descriptive effects only. Report missing prediction/causal linkage explicitly. Check complete source hashes, scope and matched support, rates finite and in [0,1], count/rate parity, symmetric geometry and complete pairs, exact archive totals. Tests include sign reversal, zero ties, support mismatch, unnormalized values and geometry invariance. Run stdlib only on free public CPU GitHub Actions, fresh exact request. Archive all individual contrasts and summary. No alteration of formal gates.

## Execution repair (no scientific change)

[49277288986](https://github.com/Kommynct/orthography/actions/runs/49277288986), job 151610651184, request 668cd1112db43c2b215a9adb510e4ef37eab4ee8: preflight and 6/6 tests passed; all 15 pins and VBT checks passed, WSE condition contrast call failed because condition label metadata reused the positional argument name `control`. No report archived; Sloan/RTNet evaluation not executed. Rename metadata fields, add full synthetic WSE condition regression, use exact fresh -02 request and sufficient checkout depth. Keep all original sources, contrasts, controls, interpretations and gates unchanged. No new or protected outcomes accessed.
