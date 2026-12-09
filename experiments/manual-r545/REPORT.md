# R554 manual refinement status

**Current locally accepted inventory: R554. Latest published inventory: R551.** The approved T007 diagnostics table is published in commit `01afec061059cdcebd824127b47e5729ddca75be`. Automatic approval review blocked subsequent R552/R553 geometry and evidence publication; R552–R554 remain local pending explicit approval. [Publication audit](records/PUBLICATION_STATUS.md) separates remote and local state.

Authoritative editable geometry: [active/inventory.svg](active/inventory.svg), SHA256 `8fdb642b68a144b7236bda4312001ffd3aa9e757e439be9d521be6ff17a6bc17`. Accepted snapshots and frozen R545 remain immutable. No assignment optimization, final typography or candidate font creation occurred.

![R554 complete alphabet, uppercase examples and required specimens](figures/R554_alphabet.png)

## Continuation decisions

| Revision | Exact geometry change | Evidence and cost | Status |
|---|---|---|---|
| R551, T007 | Move both z left terminals right30 units; keep thickness, stem and y coordinates | Ink width306.39348→276.39348. Arms survive reviewed ordinary-size and14px phase specimens. Z marker area−10.2831%; some raw pair differences decline. | Published |
| R552, T008 | Reverse 8 cup contour, filling its overlap with shaft; every curve locus stays fixed | Adds3003.287905 units². Joined base is more coherent but heavier. Width and height unchanged. Small exterior raster changes from contour-direction quantization disclosed. | Accepted locally |
| R553, T005 | Extend 7 upper attached terminal80 units over80-unit depth; retain bounds | Added endpoint cue distinguishes reviewed n/7 contexts beyond their shared zigzag. Ink area+8.8049%; repeated upper-band texture increases. | Accepted locally |
| R554, T009 | Change p foot endpoint H374→H344; preserve arch, stems, opening and thickness | Ink width348→318, natural advance400→370. Foot projection−29.7806%, base area−2.7134%, P marker area−8.9996%. No material new collision observed in inspected contexts. | Accepted locally |
| T006 | Replace x curved lower return with angular segments at fixed bounds | Ordinary-size distinction remained weak; no width gain; thinner tip section. | Deferred, original x retained |

Each decision has its own prior protocol, exact SVG, measured results and actual-render review. [Development index](records/INDEX.md) links accepted and deferred trials. [R550 report](R550_REPORT.md) preserves the preceding batch: reinforced s waists, shorter i foot and t bar, wider g counter, and generic width-following capitalization bars.

![R550 above R554, native before/after at24px and18px, both layouts](figures/R554_changes.png)

## Assignment-independent dimensions

Natural spacing uses each actual ink width plus52 units, with26-unit side bearings. Equal400 specimens retain the fixed grid as a regression control. Neither is final typography. Body reference600 units, declared baselines, physical scale and pitch stay fixed; no individual fitting or recentering was used to improve comparisons.

| Measure | Frozen R545 | R550 | R553 | R554 |
|---|---:|---:|---:|---:|
| Balanced mean36 natural advance, units | 392.967468 | 391.300802 | 390.467468 | 389.634135 |
| Mean base ink width, units | 340.967468 | 339.300802 | 338.467468 | 337.634135 |
| Equal control advance, units | 400 | 400 | 400 | 400 |
| Full62 vertical envelope, units | 929.7544 | 929.7544 | 929.7544 | 929.7544 |
| Declared pitch, units | 1120 | 1120 | 1120 | 1120 |

R554 saves **0.848247% balanced natural advance** and **0.977610% mean ink width** versus R545. Width reductions in i/t/z/p total156 units; widening g costs36 units, leaving120 units saved per balanced36-symbol run. These are geometric results. No trained-human reading outcome has been measured. Excessive vertical footprint remains unresolved.

## Strong competitors and normalization sensitivity

The final [comparator snapshot](trials/T009/comparators/REPORT.md) measured the T009 candidate before its metadata-only promotion to R554. Promotion preserves geometry and248 sampled native rasters exactly. Original T009 labels remain on comparator images for provenance.

All13 states,52 conditions and260 rendering receipts are retained. Controls include Nimbus Sans Narrow, Roboto Condensed, Liberation Sans/Serif, Source Serif4 at optical sizes8/12/20, DejaVu Sans Mono and verified Elian Bitmap Serif. Frozen/control frames are unchanged. Dotsies remains an archived compactness reference; the unavailable exact binary was not reconstructed or replaced by an invented implementation.

Percentages below compare balanced mean36 natural advance. Negative means R554 narrower. Both normalization choices remain visible because the choice changes conclusions.

| Control | Match median26 base height | Match median36 base height |
|---|---:|---:|
| Nimbus Sans Narrow | −4.20% | +9.91% |
| Roboto Condensed | −13.48% | +2.69% |
| Liberation Sans | −23.17% | −10.78% |
| Liberation Serif | −27.30% | −8.64% |
| Source Serif4, opsz20 | −28.02% | −14.83% |

Equal body-height statistics do not establish equally usable physical reading size. These measurements do not demonstrate superiority over condensed Latin typography.

The307-character provisional paragraph measures2813.082px at14px reference body,6.30px shorter than R553, reflecting nine currently p-labeled occurrences. Wrapping stays seven500px lines and vertical footprint is unchanged. Versus Nimbus, paragraph width is+10.76%/+27.08% under the two normalizations; versus Roboto,+0.41%/+19.18%. This mapping-dependent observation did not influence p's geometry or acceptance. Assignment and proportional-spacing optimization remain deferred.

## Capitalization and remaining uncertainty

C001 width-following overlines remain provisional. They improve repeated-marker separation where the original fixed-width bars overhung narrow forms. Detached dots, short bars, attachments, geometric enlargement and other generic constructions were actually rendered and compared in the earlier case study. C002 thinner80-unit bars were deferred: limited envelope saving did not justify reduced case signal. None establishes reliable trained case recognition or solves the vertical footprint.

R553's [whole-inventory review](records/R553_REVIEW.md) and [R554 update](records/R554_REVIEW.md) record each shape's structural purpose and remaining initial-target risks. Mirror/rotation relationships, shared dominant motifs, repeated-stroke grouping and residual counter fragility remain subjects for further work. The x angular trial did not resolve w/x orientation similarity. No claim that every concern is harmless follows from absence of an observed new collision.

Verified geometric/rendering facts support provisional engineering choices. Published reading research motivates hypotheses and review conditions; it supplies no R545 confusion probabilities. Qualitative review and unvalidated pixel diagnostics remain separate from human evidence. Trained reading speed, errors, comprehension, comfort, sustained reading, reader variation and equal-performance compactness remain unresolved. This inventory is a foundation for continued intrinsic refinement, not a mature or proven superior alphabet.

## Publication and continuation

The pending review package stages R552, R553 and R554 as separate proposed commits, followed by a concise evidence/handoff commit, exclusively under `experiments/manual-r545/` on `manual/r545-refinement-2026-12-08`. No future commit ID is invented. Main remains at `cd9f14c4d7f1f1371c076b123a016b03b70f11a7`; automated synthesis, reserves and immutable criteria remain untouched. Actual commit records appear in [COMMITS.json](records/COMMITS.json).

Publication is paused because automatic approval review rejected the core R552 tree, stating the latest user approval covered only the T007 table. The concrete local review package preserves source, figures, diagnostics and adverse/deferred results. Further branch publication requires approval of that prepared package. No new geometry trial has been started past this gate.
