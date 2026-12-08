# R545 independent validation

Date: 8 December 2026. Frozen candidate: R545. Validation only.

## Verdict

**Available evidence does not establish that R545's glyph inventory is objectively better than strong Latin typography or all serious English-compatible alternatives. Simultaneous improvement in fully learned reading fluidity and useful horizontal efficiency is unproven. The evidence also does not establish that R545 must remain inferior after full learning.**

The completed analysis establishes narrower claims:

- R545 preserves 36 separately rendered base forms and 26 distinct overlined capitals in the tested conditions. No exact duplicate raster occurs among its 1,891 alphanumeric pairs. This does not establish reliable human discrimination or identify the true human worst pair.
- Its frozen 400-unit cells provide a geometric width advantage over all four tested monospace Latin controls under both archived body-height normalizations.
- That advantage does not extend to the strongest measured condensed proportional prose controls. Nimbus Sans Narrow and Roboto Condensed remain narrower under both normalizations. The unfavorable archived values reproduce exactly.
- New native vector evidence identifies sampling-sensitive thin structure, counter changes under degradation, limited inter-character clearance, and a case construction whose entire case signal resides in detached overlines. These are specific test targets, not measured human error rates or grounds for declaring the inventory unusable.
- Existing constructed-script implementations are stronger and more varied than some archived comparisons suggested. Elian Bitmap Serif and SGA Regular have complete alphanumeric mappings; a mirror of the 2012 Dotsies font preserves case. Their coverage and evidence limits remain explicit.
- No applicable trained R545 reading outcomes, independent multiclass human validation, or qualified unseen-family observer supplies the missing performance comparison.

This audit therefore ends with **superiority not demonstrated**, rather than an optical promotion or a declaration of permanent inferiority. No candidate geometry, assignment, letter/digit partition, spacing or acceptance rule changed. No R546, candidate font build, synthesis run or repository mutation occurred.

## 1. Fixture, scope and evidence classes

Authoritative input is `input/orthography_R545_validation/active/R545_geometry.json`.

```
8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943
```

The JSON's `variant.mapping` maps current English identities onto storage keys; storage keys are not character labels. Rendering reads that indirection. Uppercase bodies are identical to their lowercase bodies. Exact overline rectangles come from the retained SVG, whose independent frozen hash is:

```
b271c3def71c2ea1f0c3b2204aaac9cca3be79e74b710a511ecdf45716335331
```

Geometry, SVG, mapping, measurements and all **402 files listed by the supplied lean manifest** remained byte-identical. The manifest itself is retained separately. No protected project reserve was accessed. Repository reads were limited to current instructions, state, indexes/data metadata and the exposed Phase186 report.

| Fixture property | Frozen value |
|---|---:|
| UPM | 1,000 |
| Advance of each alphanumeric and space | 400 units |
| Median base36 / lowercase26 true height | 600 / 600 units |
| Declared line pitch | 1,120 units |
| Minimum true-curve left/right bearing | 26 units |
| Maximum base ink width | 348 units |
| Uppercase bar width / thickness | 333.347368 / 100 units |
| Adjacent bar-to-bar horizontal gap | 66.652632 units |
| Construction gap above historical rounded body maximum | 75 units |

The exact vectors' bar gap is 74.527–75.5 units because historical bar placement used rounded compiled maxima. The retained construction is preserved, not silently recomputed. True curve bounds, control-point bounds, layout boxes and native raster boxes remain separate. For example, the frozen vector `x` reaches true xMax 367.3133 while its control points reach 380.6867; neither equals its advance. Archived compiled bounds differ slightly and remain historical evidence.

Evidence categories used throughout:

1. **Human measurements:** applicable only to the populations, tasks, training and displays actually studied. None directly measures R545.
2. **Geometry/rendering measurements:** reproducible properties of exact inputs and declared conditions.
3. **Qualified observer predictions:** none available for this candidate/task.
4. **Unvalidated diagnostics/visual judgments:** optical distances, thresholded components and inspected specimens. No conversion to probabilities, reading speeds or global quality scores.

### Scope classification

**Inventory-level:** balanced relations among all 36 forms, exact bounds, native raster differences, transformation diagnostics and uniform-advance geometry. These do not assign semantic merit to a shape's current letter.

**Conditional:** lowercase26 and digit-only partitions, overlined-capital construction, current-mapping prose, lexical patterns and familiar-identity interference. R545 layout width for a fixed character/space count is invariant to letter permutation; proportional competitors' widths are not. Comfortable reading size, ink extents, sequence learning and reader performance are not proved permutation-invariant.

**Unresolved:** human confusion directions/rates, true worst-pair risks, unrestricted segmentation, critical print size, trained reading speed/accuracy/comprehension, sustained comfort and performance-matched density.

## 2. Executed validation and integrity

Three parallel branches covered competitor eligibility, physical measurements and human-evidence transfer. The coordinating branch rendered frozen vectors and executed full pair/transform diagnostics. A separate reviewer checked implementation and concrete clipping/topology risks. Another reviewer is not another human experiment.

Methods and decision rules were frozen before their scoring. Later extensions are labeled adaptive: comparator roster additions followed coverage discovery; serif optical-size states were fixed before measuring them; focused illustrations followed the original diagnostic results. No extension changed a pass threshold or candidate outline. No genuine human holdout was introduced. All historical examples remain exposed development material.

### New computational coverage

| Analysis | Executed scope | Interpretation |
|---|---|---|
| Physical layout | 520 separated rows; R545 plus 12 Latin and 4 constructed references, with Dotsies restricted to letters | Advances, bounds, spaces, wrapping and nominal vertical footprint |
| Balanced layout | Equal-frequency bases and all 1,296 ordered base-pair opportunities where coverage permits | Geometric inventory comparison, not discrimination accuracy |
| Serif sensitivity | 160 rows across Source Serif 4 optical sizes 8/12/20/36/60, fixed weight 400 | Existing variable font states, no new binary or candidate change |
| Pair optics | 16 inventories including R545; 1,891 pairs × 8 conditions × 2 normalizations = 484,096 rows | Raw coverage differences, no promotion score |
| R545 pair optics | 30,256 full-form rows, including 10,080 base-pair rows | R545's two normalizers are identical, so only 15,128 and 5,040 distinct pair-condition results |
| Transform optics | 161,280 directed rows across four fixed-center transforms and two normalizations | Exact registered transformations; no per-glyph fitting |
| Sequence/case probes | Balanced variable-length runs, repeats, mixed case, historical risks, exact required specimen | Actual continuous images; no human segmentation measurement |

The old R545 visual audit covered 630 base pairs plus 260 capital/digit pairs. The new computation also includes the missing 325 capital/capital pairs and 676 lowercase/capital pairs. **Generating or scoring all pairs is not a claim that a person visually inspected every pair.** Visual inspection here covered the current alphabet/prose, condition-separated diagnostic shortlists, orientation, sequence, sampling and comparison specimens.

All optical pair rasters use one unhinted vector renderer, common baseline/origin, original filled paths and native output samples. Controls use existing outlines and default HarfBuzz shaping for strings. No glyph is independently resized, recentered or contrast-normalized. Raw absolute/squared coverage differences are integrated over a common canvas, avoiding the known shared-ink denominator failure. This repairs that arithmetic shortcut; it does not create a human observer.

The eight optical conditions include clear bodies14/18, body 14 at another raster phase and twice the sampling density, moderate blur at 14/18, stronger blur at 14, and body 10 blur stress. At the declared 96 ppi and 600 mm viewing distance, bodies14/18 equal3.7042/4.7625 mm and 0.35372°/0.45478°. They are declared test sizes, not measured comfortable or critical sizes. Chat resizing invalidates physical screen calibration.

### Review corrections and limitations

Review found and corrected mislabeled uppercase control bounds, insufficient SVG guarding, silent missing-input skipping, clipped tall/wide comparator specimens, and inconsistent hole-component counting. Corrected specimens use one globally ample canvas and baseline; no competitor is fitted independently. Initial topology counts and original receipts remain available with correction notes. Selected raster probes stayed identical after metadata repairs.

One negligible finite-canvas tail remains documented for Source Serif 4 `j`, median26/body 14/sigma1: omitted coverage8.89755×10⁻⁸mm²; interior pixels unchanged in an expanded-canvas check. R545 is unaffected. This is numerical truncation, not human uncertainty.

Preserved negative evidence includes R386's falsely favorable optical results, contrast/gain mismatch, registration artifacts, per-glyph centering errors, shared-context normalization dilution, tiny-feature failures, known-slot retrieval ceilings, missed l/0 and 4/5 and p/q concerns, and unchanged outlines producing changed native pixels. No historical review coverage was transferred to new rasters.

## 3. Horizontal efficiency: supported advantage and supported deficit

### Archived results preserved and reproduced

Same307-character development paragraph, same spelling/spaces,14 px median body. These are the historical native values, not new vector results. All120 available external-font native advance records reproduced exactly.

| Control | Normalization | Control width(px) | R545 width relative to control | R545 break-even body with control at 14 px |
|---|---|---:|---:|---:|
| Nimbus Sans Narrow | median36 | 2,212.45 | 29.44% wider | 10.816 px |
| Nimbus Sans Narrow | median26 | 2,539.20 | 12.78% wider | 12.413 px |
| Roboto Condensed | median36 | 2,359.81 | 21.35% wider | 11.536 px |
| Roboto Condensed | median26 | 2,800.48 | 2.26% wider | 13.691 px |
| Iosevka Regular | median36 | 2,921.30 | 1.97% narrower | 14.281 px |
| Iosevka Regular | median26 | 3,386.59 | 15.44% narrower | 16.556 px |

R545's archived width is2,863.734375 px. Its exact frozen-vector width is `307×400×14/600 = 2,865.333333px`. The1.598958 px difference reflects fixed-point native advances versus exact fractional vector placement. Neither result is substituted for the other.

For a control usable at body height `b_C`, linear geometric width equality requires:

`b_R / b_C = W_C / W_R`.

Against Nimbus, R545 must maintain every primary reading outcome at approximately **22.74% smaller body under median36**, or **11.33% smaller under median26**, just to tie horizontal width. Strict width superiority requires going below equality. Against Roboto the reductions are17.60% and 2.21%. No current evidence demonstrates those performance-preserving reductions. These are empirical burdens, not estimates of what trained readers can accomplish.

### Wider control roster

At14 px median body, R545's exact vector width is2,865.33 px. The native comparator paragraph widths below are separately labeled measurements; mixed rendering systems are not an optical-quality comparison.

| Existing face | median36 width(px) | median26 width(px) | Supported conclusion |
|---|---:|---:|---|
| Nimbus Sans Narrow | 2,212.45 | 2,539.20 | Narrower prose in both conditions |
| Roboto Condensed | 2,359.81 | 2,800.48 | Narrower prose in both conditions |
| Liberation Serif | 2,595.08 | 3,259.28 | Ordering changes with normalization |
| DejaVu Sans Condensed | 2,646.75 | 3,079.41 | Ordering changes with normalization |
| Liberation Sans | 2,733.16 | 3,174.05 | Ordering changes with normalization |
| Noto Sans | 2,813.59 | 3,325.19 | Ordering changes with normalization |
| Atkinson Hyperlegible Next | 2,851.81 | 3,348.09 | Very close geometry under median36; no human equivalence inferred |
| Source Serif 4 default opsz 20 | 2,879.06 | 3,404.89 | R545 narrower in these states; optical-size sensitivity matters |
| Iosevka Regular | 2,921.30 | 3,386.59 | Strongest measured narrow monospace comparison |
| DejaVu Sans Mono | 3,482.53 | 4,053.36 | R545 geometrically narrower |
| Noto Sans Mono | 3,559.28 | 4,139.70 | R545 geometrically narrower |
| Liberation Mono | 3,842.30 | 4,221.25 | R545 geometrically narrower |
| Elian Bitmap Serif | 3,360.66 | 5,605.03 | R545 geometrically narrower; learning outcome unknown |
| SGA Regular | 3,948.08 | 4,410.59 | R545 geometrically narrower; learning outcome unknown |
| Aurebesh AF Canon | 5,725.91 | 5,725.91 | Base comparison only; this implementation collapses case |
| Dotsies2012 mirror | Not defined | 1,613.38 | Letter-only compactness advantage; no digits and no matched-performance claim |

These are strong identifiable implementations, not certified globally optimal settings across every font and reader. The five-family current prose archive and twelve-face broader Latin audit remain distinct. Additional serious Latin faces and styles could change a finite frontier; the present audit supplies no universal-best claim.

### Balanced shapes, spaces and vertical footprint

At equal-frequency base36 and median26, R545's mean advance is9.333 px versus Nimbus9.490 px. Yet R545's English paragraph is wider. Proportional Latin uses smaller widths for many frequent shapes and a smaller space. The paragraph's49 spaces occupy457.333 exact-vector pixels in R545 versus254.529 font-unit-derived pixels in Nimbus: a203 px difference. This does not imply a better glyph assignment or authorize changing the frozen space.

At median36, R545 and Iosevka both use six550 px-column lines, but R545's nominal block is156.8 px high versus142.857 px: **9.76% taller**. Nimbus uses five lines and 119.149 px. Under median26, R545 uses fewer lines than Iosevka, while R545 and Nimbus both use six with different pitches. Horizontal extent, nominal line box and actual ink box are separate outcomes; no optimum line spacing is inferred.

Source Serif 4's five predeclared optical-size states change median36 paragraph width from3,266.72 px atopsz8 through2,879.06 at 20 to2,620.39 at 60. Median26 values range3,636.66–3,190.80 px. The width ordering changes under median36. A display optical size is not assumed equally usable at small text sizes. Every state remains in the results rather than selecting a favorable comparison.

## 4. Capability-by-competitor judgment

| Capability | Strongest relevant evidence/control in this audit | R545 judgment |
|---|---|---|
| Monospace horizontal layout | Iosevka; other exact monospace anchors | Supported geometric strength; fully learned terminal accuracy/search unmeasured |
| Condensed proportional prose width | Nimbus Sans Narrow, Roboto Condensed | Supported equal-body width deficit; required smaller usable size not established |
| Conventional serif/sans prose | Source Serif 4 optical states, Liberation Serif/Sans, Noto, Atkinson, DejaVu Condensed | Width depends on condition; no reading-performance ordering |
| Complete alternative alphanumeric shapes | Elian Bitmap Serif, SGA Regular | Actual implementations included; no trained comparative outcome located |
| Extreme letter compactness | Dotsies attributed2012 mirror | Dotsies wins nominal letter/prose width in its supported scope; cannot infer comfortable density or general illegibility |
| Base shapes with incomplete case | Aurebesh AF Canon and Occhino1.3 | Useful36-base controls; exact case collapse disqualifies those implementations for full case-sensitive use |
| Small/blurry alternate-script human evidence | Smartfonts research prototypes | Relevant narrow-task evidence; no directly reproducible full62 font-only competitor or asymptotic reading frontier |
| General human reading advantage | Published conventional-reading evidence | None measured for R545; no calibrated observer bridges the gap |

### Constructed-script corrections

**Elian:** the new audited Bitmap Serif implementation has62 nonempty distinct decomposed paths, including digits and unequal case pairs. Previous Elian implementation omissions do not generalize. ASCII tilde is missing; complete-document support remains outside this alphanumeric comparison. [Creator repository](https://github.com/benlk/elian-bitmap-serif).

**SGA:** an actual ASCII substitution font has62 nonempty unequal drawing paths. Underscore is missing/empty and font provenance is incompletely documented. Reported everyday use supports relevance, not measured superiority. Exact binaries were audited internally; uncleared binaries are excluded from redistribution. [Creator account](https://standardgalactic.github.io/fonts/galactic-lettering.pdf).

**Dotsies:** the 2012 mirror attributed to Craig Muth has52 distinct letter/case paths, correcting reliance on a later case-collapsed reproduction. Digits are absent. Letters advance160 units, spaces300, and ink can reach164. Its median letter extent485 differs from the 809-unit full grid, making median26 an imperfect description of total physical body. It remains a serious compactness reference, without a declaration of learned illegibility. Creator self-report describes continuing improvement, not a controlled plateau. [Contemporaneous discussion](https://groups.google.com/g/columbusrb/c/DxBp9hVTFU0).

**Smartfonts:** verified final UIST2016 paper supplies real26-letter prototypes and bounded human results, but no complete62-form source/metrics fixture was located on inspected official pages. Its case/nonletter extensions remained future work. No chart was redrawn into guessed geometry. [Final paper](https://danibragg.com/papers/Reading_and_Learning_Smartfonts.pdf).

**Eligibility:** general-purpose inclusion depends on existing spelling-preserving font substitution and arbitrary text applicability, not compactness, novelty or whether a system wins. New Alphabet's documented theoretical CRT/grid purpose supports specialist treatment independently of its outcome. Natural scripts, phonemic reforms, shorthand and untested English adaptations do not inherit native reading results. Dscript/WireScript, Tengwar and other archive leads retain their explicit verified/unverified boundaries in the competitor registry. A bounded search is not proof that no other qualifying implementation exists.

## 5. Concrete geometric and interaction targets

Labels below locate frozen forms. They do not recommend assignments. Geometric pair relations are inventory-level; interpreting a pair as two digits or as a familiar Latin conflict is conditional.

| Target | Observed evidence | What remains unresolved |
|---|---|---|
| Thin structure in `s` (B19) | At14 px clear, a0.5 coverage threshold produces5 components at phase(.375,.25),1 atphase(0,0), and 1 at 192 ppi same physical size. Native grayscale close-ups show sampling dependence. | Whether trained recognition/search/comfort suffers; no complete stroke disappearance or intrinsic failure is claimed. |
| Counters in `g`, `3`, `5`, `8` | Counter/component topology changes under the declared blur/small-size conditions; every 0.25/0.5/0.75 result retained. For `g`, the 0.5-threshold enclosed region disappears at 14/sigma0.65. | Perceived closure and wrong-identity rates; thresholded holes are not a visibility model. |
| Enclosure relatives `m/0`, `0/5` | Recurring raw-distance shortlist; actual mixed/repeated grayscale images retained. Clear-size forms retain different large structures. | Whether these are human worst pairs. The same metric also shortlists visibly different `t/1`, demonstrating why it cannot rank human difficulty. |
| Angular/branch families `n/7`, `h/q`, `s/8` | Predeclared continuous-run regressions preserve shared motifs and broad distinctions. | Crowding, feature migration and positional errors in trained full report. |
| Orientation relations | Fixed-center rotation/reflection checks flag `h/o`, `w/x`, `i/l`, `z/i` for inspection; no identity fitting or per-form normalization. | These are not exact duplicates or proven reader errors. The test does not exhaust every transformation/registration. |
| Repeated wide forms |52-unit minimum extreme ink clearance equals1.213 px at 14 px body. Repeated `m/s` runs and balanced strings are retained. | Segmentation/ownership with uncertain landing, unknown lengths and peripheral viewing. No fixed-slot retrieval can settle this. |
| Capital overlines | Entire case difference is one detached bar; adjacent bar gap66.653 units equals1.555 px at 14body. Bar heights follow each body's historical maximum. | Correct mark ownership, mixed-case exactness, all-capital fluency and case-search performance. This is provisional construction evidence, not intrinsic base-shape rejection. |
| Familiar shape identities | Current `i` is L-like and `f` is2-like, among other recognizable ancestors. | Lasting competing meanings after training. This is mapping-dependent; no penalty or replacement follows from resemblance alone. |

Native sampling, orientation, continuous-run and full shortlist figures accompany the report. Clear-size and degraded observations are separate. Earlier l/0,4/5,p/q and m/e repairs retain visible broad differences in inspected current rasters; that bounded visual observation does not certify those families safe in all reading conditions.

No target was repaired here. The list records specific material for later investigation, without selecting a new shape, width, case system or assignment.

## 6. Human evidence: relevance and limits

The focused investigation extends the archived review rather than repeating it. Full source/task/population/display/licensing boundaries are in `audit_work/human_evidence/HUMAN_EVIDENCE.md`, `source_registry.json` and `dataset_eligibility.csv`.

- **Narrow typography:** a25-reader Univers study found no significant passage-time/comprehension difference across tested widths, alongside eye-movement tradeoffs. This keeps condensed Latin in scope; nonsignificance does not establish equivalence, and its results are not directly Nimbus or R545 results. [Minakata & Beier](https://adk.elsevierpure.com/ws/files/64992734/2021MinakataBeier_EyeTracking_Width.pdf).
- **Recognition versus reading:** crowded-target training can improve target recognition much more than maximum reading speed. Whole-neighbor information matters. This blocks converting an optical pair result into fluent-reading gains. [Chung2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC2134936/).
- **Experience:** familiar upright letters tolerate closer crowding in relevant experiments. This supports treating unfamiliarity as a training question, not a permanent penalty; it supplies no numerical correction for R545. [Winsler & Luck2025](https://static1.squarespace.com/static/5ac114ac96d455c1a62e09e7/t/689bbc9858cbe10af1286d26/1755036824519/Crowding_manuscript_In_Press.pdf).
- **Width and peripheral tasks:** wider Helvetica forms improved brief peripheral target recognition in another experiment. Together with passage results, this demonstrates task dependence rather than a universal width rule. [Oderkerk & Beier](https://doi.org/10.1080/00140139.2021.1991001).
- **Reader variation:** FontMART's ordinary-font data support individualized outcomes within its restricted setting. They are not directional glyph responses or evidence about arbitrary unseen scripts. [Cai et al.2022](https://jdobr.es/pdf/Cai-etal-2022-FontMART.pdf).
- **Coexisting scripts:** fluent Serbian readers show conditional alphabet interference for ambiguous word forms. That supports investigating lasting mapping conflicts, without rejecting Latin-looking shapes. [Filipović Đurđević & Feldman2024](https://dusicafilipovicdurdevic.net/wp-content/uploads/2024/11/filipovicdurdevic.feldman.jml_.2024.acceptedmanuscript.pdf).

The evidence matrix additionally covers structural distinctiveness, directional confusion, full-report crowding, visual span, case, digits/identifiers, lexical access, dyslexia, sustained reading and display conditions. None provides R545 outcomes for those capabilities. No general dyslexia advantage is inferred from avoiding a mirror or changing appearance.

### Existing/public data examined

The supplied Geyer matrix remains a directional-confusion constraint with its anomalous row quarantined. Exposed Loomis/Phase186 evidence remains a failed observer benchmark; it was not refitted or reacquired. FontMART public metadata/schema/licensing were checked, but its processed aggregate WPM/error fields cannot validate multiclass glyph confusions. Publication-linked crowding and Serbian OSF leads were verified at paper level; inaccessible raw files leave their geometry/schema/license unverified. Smartfont tasks remain limited by training and response design.

No speculative download, author contact, new participant request or reserve access was needed to finish this audit. Public evidence establishes relevant mechanisms and limitations; it does not instantiate trained outcomes for this frozen inventory.

## 7. What would be needed to support the objective

**Inventory claim:** balanced trained recognition of the frozen36-shape set against serious controls, with actual selected identities, directional errors, worst rivals, multiple physical sizes, controlled neighbors and variable-length full-sequence recovery. Case requires separate evidence. Individual readers and rare severe failures must remain visible. A qualified observer would need independent unseen-family validation for the relevant task before supplying predictions.

**Reading claim:** a defensible learning plateau and connected-English outcomes for speed, accuracy, comprehension, sustained comfort and exact unfamiliar identifiers. Recognition of isolated learned symbols does not establish lexical access or sustained prose. Current-mapping reading results would remain conditional on that mapping.

**Efficiency claim:** a performance-versus-physical-size frontier. R545 must achieve strictly smaller horizontal extent while maintaining every other primary outcome against the strongest relevant proportional and monospace controls. The Nimbus/Roboto break-even sizes quantify part of that burden. Equal body height, fewer pixels, low blur distance or small nominal area cannot supply the missing outcome match.

No inferential interval exists for unmeasured R545 performance. Deterministic geometric precision is not certainty about readers; absence of a significant difference is not noninferiority. A finite population/condition comparison would still support a bounded result, not every reader and script.

**Completed validation decision:** retain R545 as a frozen experimental inventory with documented strengths, deficits and unresolved interactions. Available evidence does not justify the claim that its shapes deliver the required simultaneous superiority. Further assignment optimization would be a separate task and would not by itself resolve the missing human evidence.

## 8. Reproducibility and index

Start with `INDEX.md` and `HANDOFF.md`. The supplied archive remains under `input/`. New protocols, exact corpora, code, per-condition results, input hashes, source provenance and review corrections remain under `audit_work/`. `README.md` describes reproduction and external comparator inputs excluded from redistribution. `MANIFEST_SHA256.json` binds the delivered files.

Primary result routes:

- Physical: `audit_work/physical_metrics/PHYSICAL_REPORT.md` and `results/`.
- Competitors: `audit_work/competitors/COMPETITOR_REPORT.md`, coverage audit JSONs and `SOURCE_PROVENANCE.json`.
- Human evidence: `audit_work/human_evidence/HUMAN_EVIDENCE.md` and dataset/source registers.
- Optical: `audit_work/optical/PROTOCOL.json`, `results/`, `figures/` and `validation_code/`.
- Method corrections: `audit_work/human_evidence/METHOD_REVIEW.md` and `audit_work/optical/results/implementation_review_corrections.json`.

Required specimen appears in the frozen alphabet and new faithful comparison figures:

```
quick nymph bugs vex fjord waltz
QUICK NYMPH BUGS VEX FJORD WALTZ
0123456789
```
