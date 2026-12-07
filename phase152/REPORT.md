# Phase152 — native-inclusive experimental alphabet

Phase152 experimental width14/pitch24 alphabet, all 36 bases jointly from empty in Phase149; no rejected seeds. Phase150 exact 2x/4x signed refinement and actual accepted free cubic steps. Phase151 targeted group repair, zero 2x/4x full loss; stopped after signed step3 in favor of Phase152 native-inclusive branch from Phase150 step11. Phase152 signed z,1,a repairs and accepted d cubic control motion. Selected full audit: 1x/2x/4x physical/continuous/full group loss errors all zero; registered min 3.404785/3.477852/3.435879; actual-cell learned min 2.842859/2.936501/2.885899. Optical all 50653 contexts and 1000 digit-only contexts per resolution/condition intact/shift/fade all zero; exact adjacent-interaction DP parity <4e-16. All 630 continuous-overlap affine pair search, nearest s/q .147950, 0/k .150535, s/3 .150858, 0/1 .158152, no certified global alignment or human threshold. 36 components, 15 holes; angular repetition and uneven strokes visibly remain, no admission or superiority claim. Independent 1shot reserve untouched. No acquisition, no gate changes.

## Exact evidence

| Audit | 1x | 2x | 4x |
|---|---:|---:|---:|
| Physical minimum | .015774518 | .016441115 | .016747182 |
| Continuous minimum | .008355987 | .008632806 | .019937292 |
| Physical wrong | 0 | 0 | 0 |
| Continuous wrong | 0 | 0 | 0 |
| Complete-group-loss wrong | 0 | 0 | 0 |
| Registered minimum | 3.404785 | 3.477852 | 3.435879 |
| Actual cell learned minimum | 2.842859 | 2.936501 | 2.885899 |
| Digit registered minimum | 3.782461 | 3.980415 | 3.953074 |
| Optical worst all-context one-change margin | .009675455 | .010946607 | .011323385 |
| Optical worst all-context multichange margin | .019375997 | .021917537 | .022668834 |
| Optical worst digit-only one-change margin | .021135006 | .022353135 | .022710424 |

All optical margins are minima across the three tested conditions. These are provisional model tests, not human accuracy. Complete-group loss is conditional on the implemented hypothesis generator, not all possible damage. All 36 glyphs end connected (no component quota imposed). Full ownership partial assignment audit of weakest registered rival and blank at each resolution; target has lower unexplained and missing mass than nonblank alternative, with ambiguous mass still present. Capacity error <=1.1e-9; not calibrated sequence likelihood. Affine approximate screen .058395538; continuous best-alignment searches all 630 pairs (not certified global optimum), weakest s/q, 0/k, s/3, 0/1. Visually triangular-counter repetition, stroke-weight variation, dense shapes and blob-like z remain. Source-registered normalization differs from actual layout: separately scored. Matched advance controls Phase147 registered minima 2x/4x: DejaVu Sans Mono 1.996629/1.802648; Liberation Mono 2.002856/1.552122; Noto Sans Mono 1.842296/1.812651. Different vertical ink spans; controls approximate nonzero winding by XOR, no demonstrated fluency/density superiority. Four styles and overlined case only preview, not validated.

## Reproduction and provenance

Phase150 source seed 150001, exact 12 signed steps, 3 accepted actual cubic steps. Phase151 seed inherited; completed signed steps 0–3, stopped remaining search for the better native-inclusive branch. Phase152 seed 152001: actual 3 signed transactions id4,9,32 and one accepted cubic motion id3 control coordinate95 delta -.36 (126 valid trials, 6 exact audits), 1x/2x/4x acceptance within provisional guard family only. Exact selected checkpoint from completed Phase152, not its signed-only predecessor. Phase152 input is Phase150 step11. Phase151 input is Phase150 step8, not reused for Phase152. No rejected seed reuse. Earlier aborted signed-only audit superseded by complete final selected audit. Local CPU, no paid Actions. All processes ended. No independent reserve access.

Extract code.tar.xz and the three results archives at repository root. Prior Phase145–149 archives contain dependencies and frozen development evidence. Corpus root must point to pinned repository corpus. Set OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1. Commands:
```
python -m phase150.refine phase150/input.json phase150/replay --corpus-root CORPUS_ROOT --steps 12 --count 18 --curves 3
python -m phase151.target phase151/input.json phase151/replay --corpus-root CORPUS_ROOT --steps 5 --count 32 --curves 2
python -m phase152.native phase152/input.json phase152/replay --corpus-root CORPUS_ROOT --steps 3 --count 28
python -m phase151.audit phase152/replay-audit --corpus-root CORPUS_ROOT --design phase152/selected.json
python -m phase146.render phase152/selected.json phase152/replay-preview
```
Phase151 replay may go beyond stopped checkpoint. Exact completed audit in phase152/final-audit/diagnostic.json; preview/chart.png and specimen.png in results archive. Final curves in joint-run/curves.json. Runtime Python 3.13, numpy 2.3.5, scipy 1.17.0, shapely 2.1.2, skimage 0.26.0, fontTools 4.63.0. No new dataset. Gate status unchanged.

## Archives (SHA256)

- code.tar.xz: 950c16606a1f622a96cec487b2bc536a8aa866c9a2b4993affd57036e0b19ed7
- phase150/results.tar.xz: 877d42f3d94b35d82fa3971a72efa015f76d1e536711b5a984b8134323be1e0a
- phase151/results.tar.xz: 39d2df98935a7d6e13e7b892ed34a572a67ec0f1a0f05fa82c54626e723e39e2
- phase152/results.tar.xz: 2e2e0e6de6381061083713263e6355b0d1f8ceaa15c861593c2b4ae724e49817

## Next

Do not restart from rejected historical designs. Correct angular family and transform-near pairs in live design, exact native/group/context and digit checks. Improve contextual learned observer specificity on already-acquired development evidence; freeze before independent reserve. No new acquisition by default, no acceptance-v1 modifications, no observer/solver/candidate admission. User requested alphabet; shown for inspection, no essential question or participant task.
