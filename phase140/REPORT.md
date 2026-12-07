# Phase140 — prospective diagnostic shape matching

Status: ready for user pilot; no participant responses received. Not an alphabet, observer admission, or acceptance-v1 modification.

## Rationale

Phase139 verified user-provided 29enc and demonstrated held contrast-array relational preservation, but color transfer and count/exact calibration fail. No source with the required novel filled-shape matching and controlled attenuation/ownership perturbations was located. Instead of another unvalidated synthesis run or broad download request, collect a short prospective discrimination test.

Protocol and amendments were committed before this stimulus freeze: 4c82546e5abefaef1a1e89ab1fb9cfa7d4fb1c55, 611253904f6232552280c0aacc11cbd169162845, f7abdb8e27debef8b6409e9d920429b3d3976ff9. Initial 120+120 diagnostic-pair search produced only 3+2 robust disagreements; second 320-pair enriched fade search yielded only one. Both rejected. Third search conditions nuisance integration on known perturbation mode, with equal-weight possible affected-part masks and fade grid 0..1 step .125 or lateral shift grid -4..4 step .5. Three likelihood temperatures .001/.003/.009. This is an oracle-component diagnostic, not a learned observer or calibrated probability model. Compare fixed blurred-pixel distance, Phase137 continuous gradient correspondence (central crop in sequence), and nuisance-marginalized full query. No reused alphabet geometry.

Seed 1402028; 173 fade and 59 shift coarse pairs; each produced 23 fine-resolution robust disagreement proposals. Freeze 14 per type and four fresh intact controls per type plus four practice. Fixed and marginalized rankings stable between 2x/20 and 4x/48 and all three temperatures. Contour sign stable in 23/28 disagreements. All selected disagreements favor the same direction, despite looking for reversals; therefore deliberately enriched cases, not representative error rate or general proof of superiority. All 14 shifted cases cross a cell boundary (fraction .029–.241). All 40 families distinct; balance seed 1402029 fixes equal correct response position and hemifield per type and condition. Runtime randomizes trial order only. No feedback in test. Do not inspect scoring key before participation.

## Frozen evaluation plan

Report every main trial, including unsure and too-small separately. Primary: target/rival/unsure/too-small counts on the 28 disagreement trials, separated by fade and cross-cell shift. Compare actual chosen option with each model prediction, conditional on informative choices and unconditionally (uncertain reported separately). Report contour stable-resolution subset separately, not a retrospective exclusion for other models. Report all eight intact controls and all presentation intervals; use controls/timing to interpret data quality, not cherry-pick trials. Single reader exploratory; independent readers useful, no repeat by same reader. No production observer admission on pilot, no change to immutable acceptance criteria. Use outcomes to decide whether uncertainty about ownership and survival warrants richer set-relative readout and to design independent confirmation.

## Exact artifacts

Artifact shape-matching-test.html delivered in conversation. SHA256 e00c3778016ff076771aac88a67e0b2b203b11d80de5bee3c9ff86f87a49b903.
trials.json SHA256 a3e438546db58ab9e44cc4d2c5602d0a172a29665b4de5f24ad7064102ed4379.
Full key.json SHA256 d9f30927c1c04beeb880ce58124ed87675087d0abc3f0d3cf4e813330fb0abb5.
Full source.tar.xz (17616 bytes) SHA256 86190fc561d0ebd19d2c6494ecfebdda0f89439c489a294ced8f439472d4d960, Git blob hash da4c0d14aef8218969824e07c327f9bad8bc949a. This archive is a separate conversation artifact, not transferred to Git; it contains exact generator, both failed pilots, contour reference, full scoring key, template and browser check. Minimal frozen scoring key and report are in Git. Archive intentionally not part of participant-facing test. Source hashes:
- generate.py 99b11f3cd2ba6918ec353c8e14adb8f98479fe221704631475de07ce431e2f9c
- generate_pilot.py c9533f7e61d7b9bcb5f0923d934407d4c6aa5edbc9373cf881a11ff57cb8d0ce
- generate_second.py 8823999dafc735020ebaa862e4821387bd5d69406978421c9d03782ed7e868d0
- contour_reference.py 20030ed9d25545b9bc8b3d3ef12fad0cbdd054a01cd4a609c9a0afed00d5f4f4
- test-template.html 921076d30119dec91eccbb8b1a1add78418725dbbfa5ba38d97dd6e84d6fd426
- browser_check.py 918c9bcce2cfb1068efbc803fe1425b3c53654d0e15cb894ead8951c4fba57fa
- browser_check.json 0ed12cfbb7dd181f23e75ffd083b64a6b689e0f41b83e92348c74ce4986c657e

Installed versions numpy 2.3.5, scipy 1.17.0, shapely 2.1.2, Pillow 12.3.0. Third generator replay before balancing reproduced trial PNG bytes; deterministic balancing applied and checked, final combined script not independently replayed end-to-end. All PNGs decoded, dimensions checked, trial IDs and families unique; options/hemifield balanced. Node syntax check passed. Headless Chromium 144.0.7559.96 file URL blocked by administrator; no restriction bypass. In-memory test of same HTML passed 40 trials, mandatory calibration, all four response codes, unique order, practice boundary, download identical to backup JSON, no browser errors; virtual-clock presentation frame interval 208ms on all. Physical timing, luminance, eye fixation unvalidated. OLED background, card geometry calibration mandatory; nominal .8 degree cell height, 3 degree center eccentricity, 200ms exposure. Results local JSON only, browser technical context included. No participant data yet.

Next: collect one or more independent pilot response JSONs. No new alphabet or gate change.
