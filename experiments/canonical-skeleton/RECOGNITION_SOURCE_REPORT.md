# Existing human recognition data — 2026-12-12

**Existing-data acquisition only. No recruitment, new human experiment, outcome-value interpretation, prescore, independent qualification, model fit, synthesis, or protected access.** Phase186 acceptance and all reserve/failure classifications remain unchanged.

## Executed source audits

Four free public CPU GitHub Actions runs succeeded:
- [48912874477](https://github.com/Kommynct/orthography/actions/runs/48912874477): [metadata](results/recognition-source/recognition-source-20261212-01/source.json). Six archive roots.
- [48913074673](https://github.com/Kommynct/orthography/actions/runs/48913074673): [source schema and Figshare metadata](results/recognition-source/recognition-source-20261212-02/source.json). Pinned source documents, CSV headers, ZIP central directory; participant values unopened.
- [48913362249](https://github.com/Kommynct/orthography/actions/runs/48913362249): [targeted schemas](results/recognition-source/recognition-source-20261212-03/source.json). Verified actual Wyllie workbook; first Loaiza targeted traversal hit 80-page bound without candidate records. Preserve that incomplete result.
- [48913583968](https://github.com/Kommynct/orthography/actions/runs/48913583968): [complete targeted analysis directory and workbook headers](results/recognition-source/recognition-source-20261212-04/source.json). Narrowed Loaiza traversal to the verified 04_Data&Analysis folder: 26 pages, no unvisited queued pages, four deliberately skipped other root folders. Four tests passed (source metadata and synthetic workbook header isolation / traversal priority). No response values parsed. Large raw CSV failed the explicit 25 MB source download bound, not a claim that it is unavailable.

## Loaiza et al. — first priority for exact offered-choice shape evidence

[Paper](https://doi.org/10.3758/s13423-023-02408-w), [public OSF a5wbv](https://osf.io/a5wbv/). Published Experiment 3 is E4 in preregistration, sixth in the README's numbering. Its test is 3AFC recognition of studied shape: correct target, another studied lure, and a novel-to-trial shape, with attentional cue manipulation. Concrete and abstract shapes; this is delayed visual recognition/binding, not fully learned orthographic naming.

**Verified actual source bytes / headers:**
- `z7nc8`, 3,917,348 bytes, SHA256 `5dfb9698ae5cef6364ff729f7b6d785151f0c0d12fb6bb017acdac13ab854b83`: `data_preprocessed_anon.csv`, E6 label. Columns include ID, trial, ltmCond, block, retroCueCond, response, recall_targ, recall_lure, recall_new, retroCueItem1/2, lure_neighbor, lure_cued1, test_col, test_1targ, test_2lure, test_3new, study_shapes1..10 and study_colors1..9. This is a verified trial schema with designated choice identities and response fields, not just aggregate accuracy. Their coding, exact experiment version and consistency remain to be certified.
- `64415dd518ff9114ff0483a0`, 292,660 bytes, SHA256 `18736159de189286369032a5e1fff79b25eb00a6313d64fafddb6891776c46c7`: smaller E6 preprocessed source, same essential target/lure/new and response columns. Do not assume independent readers or combine with z7nc8 without source/overlap audit.
- `64415ddc9e8e1c15341e2be3`, 11,716,008 bytes, SHA256 `a83837f54aaf9873b11fd6062cc766188d17665f831a51b1ca89795ab0292ef2`: raw source schema includes task stimulus/answer, response, resp_order_item1..3, resp_options_item1..3, target/lure/new and study shapes. Establish which preprocessed file it corresponds to before joining.
- `5928n`, 142,067,968 bytes, metadata SHA256 `f8cbe3ff2028d7bc7ff328297b99175c05d068ae023b585de91ad1d6e8e8e589`: public raw file metadata only; over 25 MB bound; no bytes/headers verified.
- `vu6pq`, verified stimulus archive SHA256 `11e686f99aeab8f9f6ea0e7412407214cc0c46559b73537b87d3fcdbe4071930`, 3,890 files including 3,864 PNGs, two JAS and two HTML plus JS/CSS/maps/SVG/WAV. Central directory only, zero members opened. Exact E6 asset correspondence and render conditions not yet established. Do not execute archive code.
- Author preprocessing code `v3csp` SHA256 `7f104378b6cd46e48dbbe044a4e4f9acdd9fee34e25df874d49de90845ed6ac7` maps study shapes and selects response/recall/test fields; README `bszy5` SHA256 `7e633fbaf6c70e71e1fe7148dbd3ac62d3f115b3ce2cee40e4e2bb29f336e52c` documents label correspondence.

**Completed follow-up:** [source and model report](results/loaiza-binding/loaiza-binding-20261212-02/REPORT.md). Actual E6 b26tw ZIP and pgtye task JSON verified. Main 60 groups/18000 test plus 4800 calibration; smaller processed file is 22-group calibration-only pilot, no pooling. 504 linked 148px assets per family, all three offers and selected shape ID semantics certified; original cue-label discrepancy 1308 trials corrected from positions before outcomes. No exact physical/browser parity. All 18000 retained responses DEVELOPMENT EXPOSED; seven frozen models, 125 crossed folds, lead fails. 34699 family-specific directed pairs, none >=5 offers, cannot qualify worst individual errors. The earlier vu6pq material was not exact E6 and was not used for fit.

## Wyllie et al. 2026 — familiarity and temporal selection

[Paper](https://doi.org/10.3758/s13423-026-02998-1), [Figshare v1](https://doi.org/10.6084/m9.figshare.31026025.v1). Published methods: E1 40 readers in two native-language groups, 96 test trials each, eight Hebrew and eight English letters (plus digits), four choices including target, post-target and two nonstream foils. E2 20 English speakers, distractor manipulation; E3 20 English speakers, blocked two-choice target/post-target options. Fonts Arial Black, Aharoni, Guttman Haim with reported Hebrew stretching; exact displayed pixels and online geometry not verified.

Public Figshare API lists one XLSX, file ID 67400445, 2,284,058 bytes, MD5 `62359613f858f2b9b9a2f3b65b19130a`. Actual downloaded bytes verified SHA256 `d159529ba0aee18f4bddfb05b02c07a389abad41794a415492c7e22321c3888d`. Experiment 1–3 worksheet headers contain Subject, Native Language, Block, Trial, Target, Target Type, Response, Accuracy, Reaction Time, Target Position, Familiar Target and RSVP_01..15; E2 includes Distractor Type/Letter/Lag and Familiar Distractor, E3 Block Type. No explicit offered foil or response-position columns. Header only, all participant rows unopened; no license inferred from null metadata.

Potential complementary temporal interference/familiarity data. If Response encoding is actual letter identity, E3 target and post-target offer can be derived from its documented two-choice sequence after source-only schedule verification. E1/E2 four-choice exact offered identities absent in verified headers, cannot fabricate foils or assume known offer denominators. Workbook does not supply original fonts/pixels, code available only on request per paper; no contact. First worksheet codebook status unresolved. No independent qualification.

## Other leads / dispositions

- [Peto 2025](https://doi.org/10.1007/s10339-024-01244-7): four learned symbols and 80 four-choice practice trials; ordinary public OSF kb9qc API 401, no private/view-only access. Binary main task cannot substitute.
- [Mohr 2018](https://doi.org/10.1371/journal.pcbi.1006621): 85 readers, four symbol/key mappings per block; public repository README/source tree lists Human_data.mat, no original full stimuli verified; runner API 403. Association learning is confounded with recognition; do not equate early learning mistakes with pure visual confusion.
- [Yencken Kanji Tester](https://lars.yencken.org/datasets/kanji-confusion/): exact documented response/users URLs from Phase166 both HTTP403 on ordinary HEAD. No archive bytes.
- Shechter OSF 643b2: complete 10-file metadata inventory; contextual familiar Hebrew supplementary only; orthographic feature p4q9u 7-file metadata inventory, familiar letter context; Kamble bx8h3 public 401, binary choice.

**Decision:** Continue existing-source acquisition, not participant recruitment. The Loaiza E6 data provide the strongest verified new offered-choice structure; Wyllie the strongest cross-familiarity/temporal source. No missing source fields fabricated. Neither is yet a qualifying independent learned-glyph witness. No further exposed-fold optimization; preserve all seals and pause synthesis.

- SFU feature attention: [source-only report](SFU_FEATURE_SOURCE_REPORT.md), official lab public repo pinned 7cb7bddb74da859080513997ba552caeb9a709f6, three exact Git blob/SHA256 verified response/gaze headers and five original Summit download links. No outcome values parsed, not independent recognition.
