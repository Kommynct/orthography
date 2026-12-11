# Human evidence — compact live audit (2026-12-11)

**Decision:** Collins (2024) provides new **real directed human confusion counts**, suitable for exposed **development only**. The Phase186 independent unseen-alphabet/frozen-observer gate is still **blocked**. Full source-by-source historical audit survives at [pinned Git revision](https://github.com/Kommynct/orthography/blob/6f2b3d1de838d600c93eb202cc648b5db26f889a/experiments/canonical-skeleton/ONLINE_EVIDENCE_AUDIT_20261211.md); do not repeat chronological discovery logs.

## Collins (2024) — source actually acquired

- **Original:** Allan James Collins, *Visual and Decisional Processing Differences Between Category Learning Tasks* (Miami University 2024), [OhioLINK dissertation PDF](https://etd.ohiolink.edu/acprod/odb_etd/ws/send_file/send?accession=miami1720953125618705&disposition=inline), supplied by user. Methods PDF pp.20–22; Figure 7 p.89; Appendix A matrices pp.110–120. The PDF itself is external, not committed.
- **Extracted:** [Collins development counts CSV](evidence/development/collins_2024_confusions.csv), fields `observer_id,pdf_page,target,response,count`. Eleven actual respondents (1,3–12), nine presented shapes, nine response identities, all **891 cells**. Counts are copied from published tables, not synthetic.
- **Counts:** 11×9×160 = **15,840** target presentations; **15,679** chosen identities: **6,947 correct**, **8,732 incorrect**, plus **161 inferred omissions**. Accuracy **44.31% of responses**. Pooled O1S2→O2S2 = **476/1760**; reverse **202/1760** (choice/decision bias may contribute). Distinguish selected errors from missing answers.
- **Shape specification:** circle radii **2.4, 2.8, 3.2 cm**, radial orientations **35°, 45°, 55°**, line length **5.7 cm**, RGB128 gray background, 1920×1080 display, 103-cm viewing distance; 200-ms presentation. The provided figures are render examples; original deployed image files, exact stroke widths/anti-aliasing and trial-level contrast/RT records were not acquired.
- **Permitted:** fit or challenge a general optical/skeleton/choice model using reader-aware, labeled **development** comparisons. **Excluded:** independent glyph-family qualification, fluent alphabet reading, crowding and full English outcomes. No retrospectively claimed prescore freeze.

## Other leads (screened; do not ask owner to re-download)

| Source | Observed evidence | Limitation |
|---|---|---|
| [Letter Similarity Archive](https://obereed.net/lettersim/) | True familiar Latin 26-way human target/response counts | Familiar Latin/exposed, no new unseen family |
| Loomis Latin/Braille; [Phase186 report](../../phase186/REPORT.md) | Genuine exposed errors (six shared readers); DINO/elastic observers failed severe tails | Not independent, no gate promotion |
| [Pfaff unfamiliar letter naming](https://github.com/Thomas-Pfaff/Thomas-Pfaff.github.io/blob/main/csv/letternaming.csv) | 441 responses, 49 readers, nine glyphs, training groups | Only binary correct/incorrect; **no chosen rivals** |
| [Higuchi & Kobayashi kana](https://link.springer.com/article/10.1007/s12144-021-02664-w) | 4,278 human pairwise similarity/reaction-time measures | No wrong-identity choices; publisher XLSX bytes not inspected |
| [Hebrew letter names](https://spell.psychology.wustl.edu/HebrewLetterNames/TLKHebrewLetterNames.pdf) | Common mistaken identities among 645 children | No complete accessible per-reader 27×27 matrix |
| [Pseudo-Sloan OSF](https://osf.io/85h6e/files/osfstorage) | ROAR code describes true six-option chosen-button logging and source pseudo-glyph SVGs | **Response download requires access** (anonymous HTTP401; user confirmed); do not contact authors or query restricted endpoints |
| [Janini 2022 visual search](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1010522) | Human search/target judgments | Not multiclass identity |
| [Solaja 2025 novel alphabet study](https://www.cambridge.org/core/journals/language-and-cognition/article/catching-a-captcha-the-impact-of-variable-input-on-the-processing-of-emerging-orthographic-representations/0602E164E27BD2A839EF1E58275EE8D5) | Training + same/different responses | Not wrong-letter responses; source bytes not inspected |

Pseudo-Sloan artifacts retained unmodified: [loaded executable 24+conditional16-trial schedule](PSEUDOSLOAN_LOADED_DESIGN.json), [public source pins](PSEUDOSLOAN_PUBLIC_SOURCE_PIN.json), [synthetic adapter](pseudo_sloan_adapter.py). Unsent `PSEUDOSLOAN_ACCESS_REQUEST.md` is purely historical and **not permission to contact** anyone.

## 2026-12-11 independent-family source check (post-observer freeze)

No **new** directly verifiable archive met all conditions: unfamiliar visual glyphs, authentic presented pixels, actual target→chosen multiway human selections, complete opportunities, and unrelated source/readers. Do not mistake other human visual tasks for independent wrong-identity qualification.

- [Omniglot original images](https://github.com/brendenlake/omniglot/): 1,623 glyph identities and handwriting examples; original class labels/drawings are **not** a released human incorrect-choice benchmark.
- [Özkan et al. 2026 braille study](https://doi.org/10.1186/s41235-025-00690-x): 24 fluent tactile readers, **same/different**, not visual 26-way selected wrong identities, despite open [OSF data](https://osf.io/98ek7/?view_only=89a6a4203f6b4450ae93e4d0033635e3).
- [Arbel et al. 2020 OVAL](https://doi.org/10.1371/journal.pone.0242619): novel 11-character orthography with a directed confusion figure, but subjects received **auditory sonification**, not sighted glyph-identification. [OSF materials](https://osf.io/fu5tg/) not used for visual evaluation.
- [Pelli et al. 2006](https://doi.org/10.1016/j.visres.2006.04.023): unfamiliar/foreign alphabets tested, but accessible publication establishes contrast thresholds rather than verified individual full target→choice records with exact source rasters.
- [Spatial-complexity ordinal symbol learning](https://doi.org/10.6084/m9.figshare.11954514): human judgments of which of two novel symbols is larger; not chosen-wrong identity.
- [Chinese/synthetic 26-way spatial-frequency study](https://pmc.ncbi.nlm.nih.gov/articles/PMC5749648/): human reported identities, but a directly inspectable complete raw target/actual-choice archive was not verified; not presume it exists.

**New reproducible prescore contract:** [INDEPENDENT_PRESCORE_V1.json](INDEPENDENT_PRESCORE_V1.json), [prescore/evaluator](independent_prescore.py). Public [36-test check](https://github.com/Kommynct/orthography/actions/runs/48841143032) verifies geometry-only source manifest, distinct provenance, source hash verification, explicit chosen-response opportunities, strict omission bookkeeping, frozen prior-commit verification and whole-reader uncertainty. Its synthetic unit fixtures are **not human evidence**. Frozen geometry module remains unqualified; Collins beta=9.6/lapse=.4 at original search-grid boundaries. Original `acceptance-v1`, data ledger and untouched reserves remain authoritative.

## Auckland pictograms — original vectors acquired, exposed probe only

- **Public source:** Hamm et al. (2018), [Journal of Vision paper](https://doi.org/10.1167/18.3.13); [Dakin Lab ten original SVGs](https://github.com/dakinlab/OpenOptotypes/tree/6ac435c63893ddb6706ec08dfdc1a6bf381a8d39/TheAucklandOptotypes_TAO/svg-stroke), Git pin `6ac435c63893ddb6706ec08dfdc1a6bf381a8d39`; noncommercial CC BY-NC-SA 4.0, source images not redistributed. Original displayed pixels/retinal size per trial **not** recovered.
- The publication displays pooled **rounded 10×10 human target→selected-choice proportions**. No direct published complete reader-level raw responses or exact target opportunity counts were verified. This source is now **EXPOSED**, and cannot provide prospective independent qualification. It can challenge a model qualitatively only, without guessing counts or identity mappings.
- **Reproducible model-only probe:** [metadata/source hashes](TAO_EXPOSED_SOURCE.json), [code](tao_exposed_probe.py), [12-test public Actions success](https://github.com/Kommynct/orthography/actions/runs/48843751179), [report](results/tao-exposed/tao-realvectors-20261211-03/REPORT.md), [exact model probabilities](results/tao-exposed/tao-realvectors-20261211-03/results.json). Vector bytes fetched and verified by immutable Git blob, rasterized at 64/128/256px; no human outcomes were scored.
- **Important generalization warning:** frozen Collins beta=9.6/lapse=.4 predicted 99.04–99.81% of wrong-response probability through *uniform lapse*. Max rival probability conditional on being wrong: **11.49%**, essentially nine-way uniform (**11.11%**). Stable 10/10 ranks at tested raster scales do **not** imply meaningful prediction of which identity is chosen. The paper shows much more concentrated off-target rows at some tested sizes, but pixels/conditions and cell correspondence are not established. No observer admission or solver restart.
- Next: seek fully accessible original visual rasters and **raw target→chosen identity counts with exact offerings and independent readers**. Keep `INDEPENDENT_PRESCORE_V1.json` and protected reserves frozen; never calibrate on this Auckland outcome figure.

## Still required to lift gate

Unseen source/family + disjoint readers; actual presented unfamiliar alphabet glyph pixels and identities; **real target→chosen rival** with complete offered sets and exposure; enough mistakes to test worst pairs and absolute risk; predictions frozen before outcome evaluation; credible learned reading. A reader split of Collins is NOT an independent glyph-family test. Maintain [global exposure ledger](../../history/DATA.md), [frozen acceptance protocol](../../ci/protocols/acceptance-v1.json), and unchanged research inventory.

## 2026-12-11 follow-up search (new candidates screened; no qualification)
- [Alphabetic letter identification: effects of perceivability, similarity, and bias](https://pmc.ncbi.nlm.nih.gov/articles/PMC3271710/): familiar Latin; principal fitted method has 2-AFC target/foil trials (650 directed off-diagonal cells), not novel multiway wrong-identity responses. Useful conceptual separation of perceivability/similarity/bias only.
- [Wiens 2026 NEMAR nm001132](https://data.nemar.org/nm001132/v1.0.3/): directly discoverable EEG task/dataset, but stimuli are **digits and Latin letters**, not independent unfamiliar glyph family; do not spend as new-glyph qualification.
- [2026 visual ambiguity resolution study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13143824/): object identification using two-tone Mooney images and noun labels; natural-object identity learning, not tested unfamiliar script. Not direct orthographic shape-family validation.
- [2025 VR glyph legibility](https://www.frontiersin.org/journals/virtual-reality/articles/10.3389/frvir.2025.1579525/full): actual left/right matching and invisible responses, but primarily binary discrimination of known writing-system glyphs; no verified multiway chosen-glyph outcomes.
- [Zhang et al. 2012 multiway character crowding](https://psy.pku.edu.cn/static/main/uploads/faculty/zhang_jun_yun/%285%29%20Zhang%20et%20al.%2C%20JOV%202012.pdf): ten-option character report under visual crowding described; original per-reader chosen-choice source archive and unfamiliar novel glyph conditions not verified. No qualification claimed.

**Outcome:** no directly verified downloadable new qualifying unfamiliar visual-symbol multiclass human-choice archive. No access-control bypass or researcher contact attempted. New v2 exposed-source-only diagnostic is **not independent human evidence**.
