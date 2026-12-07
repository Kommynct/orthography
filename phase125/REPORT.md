# Phase125 — actual human crowded central-report likelihood

Phase119 unchanged. Legacy workbook blocker resolved locally with installed FreeXL 2.0.0 (no install). Exact archive SHA256 da90732a87939ee4116d1df3a7f83b60e26a04856d88385072bb2297789579bc. Both XLSs decoded and validated against XLSX metadata; no raw participant records redistributed. Source DOI 10.1016/j.cortex.2023.10.021, 14/13 included readers in two experiments. The archived `PROTOCOL.md` and `SCHEMA_CORRECTION.md` precede response fit, `CALIBRATION.md` (936780c) precedes held evaluation.

## Source semantics

Exp1 2641 adaptive threshold records; Exp2 5728 raw, including 1953 threshold and 3775 accuracy-phase records. Accuracy phase 655 fixation breaks, remaining 3120 exactly 13 x 80 x 3. All 3775 item codes match Experiment sheet, familiar/unfamiliar condition codes 3/2. Actual raw flanker names misleading: 'inner' is **farther** from fixation and 'outer' nearer, as determined by Hebrew right-to-left digit string and recorded hemifield. All crowded trials in both studies agree with that mapping, not the invariant position stated in README. Target precedence handled on repeat identity; all included modeled raw accuracy and type labels match actual choice. Stimulus spacing constant .1 degrees and eccentricity 5 degrees; omit constant covariates. Font width constant per reader in accuracy phase and thus not a causal size effect. Source font version and exact raster remain unknown; this is a trained-reader identity/position choice model, not geometry, full sequence report, or reading speed.

## Results

6 development readers x 48 items x 3 = 864 valid, 3 calibration readers x 16 items x 3 = 144. 15 L-BFGS-B fits, each successful; analytic gradient independently directional finite-difference checked. Five predeclared models, ridge selected only on calibration. All choices 1..22, including one label never observed as target in raw metadata. No guessed visual templates. Actual choice probabilities normalized. A base response/rival and correct terms; B adds symmetric flanker-match, C replaces B with physical side/farther indicators, D adds observed-context frequency to correct logit, E also to left/right flanker logits. B selected on calibration, no selection on reserve.

| Model | Calibration NLL (144) | Reader-only (576) | Joint reader/item (192) | Item-only (288) |
|---|---:|---:|---:|---:|
| A | 1.469851 | .892440 | 1.085220 | 1.069479 |
| B selected | 1.342668 | .865817 | .998088 | .972906 |
| C | 1.343887 | .868765 | 1.010763 | .975571 |
| D | 1.390557 | .875007 | 1.024212 | .989000 |
| E | 1.421920 | .898525 | 1.078953 | 1.016866 |

B reduces NLL 2.98%, 8.03%, 9.03% respectively; wins 4/4, 3/4, 6/6 readers and 27/48, 13/16, 11/16 items. Group-paired NLL reduction ranges [-.018907,.282111] across four joint readers and [-.012545,.220173] across 16 joint items. Repeated trials and small cohorts preclude independent trial confidence intervals or broad population conclusions. No independent support for extra positional or frequency coefficients under this split; not evidence that lexical or hemifield effects don't exist. Calibration set very small and poorer-performing than held readers; between-reader variation not resolved.

| Joint event | Observed | A | B |
|---|---:|---:|---:|
| Target correct | .776042 | .8388 | .8344 |
| Wrong left-only | .067708 | .0111 | .0301 |
| Wrong right-only | .046875 | .0107 | .0295 |
| Both-flanker ambiguity | 0 | 0 | 0 |
| Other wrong | .109375 | .1393 | .1061 |
| Wrong farther match | .036458 | .0116 | .0320 |

Correct event NLL slightly **worse** with B (.486812 to .494265 joint); conditional wrong rival NLL improves (2.671962 to 2.249626 joint). Reader-only correct NLL .420272→.420668, wrong conditional 2.666359→2.513786. Item-only correct .428543→.430495, wrong conditional 2.929994→2.479593. Joint left/right intrusions still underpredicted; calibration observed correct .701389 vs B .843358, far match .118056 vs .021477. Do not optimize this as target-recognition or position-error calibration. Human flanker identity explains some rival confusions above target-only confusion, but actual feature ownership, width/spacing effects, asymptotic fluency and geometry remain unresolved.

## Reproducibility

Exact repository source blobs xls_source.py a3bd38e5c64e286fc41626263f56b5b1ff0d5f37 and central_report.py 28f2be94749e5af14c1a4dc72a32314ae7bf7476 verified equal local git hashes. Environment Python 3.13.5, numpy 2.3.5, scipy 1.17.0, openpyxl 3.1.5, FreeXL 2.0.0. From phase125 directory:

```sh
OPENBLAS_NUM_THREADS=1 python central_report.py ORIGINAL_ARCHIVE fit results
OPENBLAS_NUM_THREADS=1 python central_report.py ORIGINAL_ARCHIVE eval results
```

Independent repeat of full fit and evaluation in same environment produced byte-identical weights and both result JSON files (cmp). SHA256 weights.npz 3421e9c91f253dd0709e4d0d578e03b3b553e10a09016520b2db090083e40cbe, calibration.json b2c090475d388452dd12fba63b9ac72d65947a99a37d3dc7f6611726a5ff0670, evaluation.json 7611ae92d7094316bd4ef3374780a00dfba566e2a43f9f38e795bdf2ab908b3c. Exact local outputs not yet transferred to repository; summary and exact executable source archived; hashes permit replay validation. Exp2 holdout reader/item outcomes used only once for prospective validation; do not reuse as blind. Remaining combinations may be evaluated as within-reader/item data, not as source-disjoint validation. Exp1 and Exp2 threshold rows not fit. No Actions or paid use.

## Next

The position/identity mechanism is supported only for wrong central reports; use as a separate empirical comparator, not a geometry-based observer or objective. Prioritize independent stimulus-linked actual identity responses with physical geometry and multiple positions/spacing (including exact original displays for novel or familiar letters), e.g. archived Cutler partial-report development with spacing if reconstructable, or new independent source family; separate lexical and visual evidence. A positional-assignment mixture calibrated on actual crowded behavior should be compared prospectively against target-only and shared-trial alternatives. Do not keep tuning arbitrary distance weights or treating correct rates as inferred from geometry. Resolve concrete observer disagreements and validate structural/physical transfer before full-count geometry synthesis. No gate changes.
