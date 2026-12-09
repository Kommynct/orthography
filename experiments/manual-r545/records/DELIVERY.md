# Delivery and reconstruction

**Current continuation:** localR554; remoteR551 plus approved T007 table at01afec061. See [PUBLICATION_STATUS.md](PUBLICATION_STATUS.md) and [R554 review](R554_REVIEW.md). The earlier publication description below records the completed R550 batch; continuation files remain staged, not published.

Branch: `manual/r545-refinement-2026-12-08`, rooted at unchanged research commit `cd9f14c4d7f1f1371c076b123a016b03b70f11a7`. All experiment paths live under `experiments/manual-r545/`. Baseline import commit: `747b83be059ac1b333b68e19d9844b0ae4bed349`; first accepted s revision R546: `c5f4e70b06702a0ada8543bc1247ef851aa08007`. Subsequent accepted revisions occupy separate commits in branch history; [COMMITS.json](COMMITS.json) records their exact commit IDs.

## Revision identity

| Revision | Exact editable SVG SHA-256 |
|---|---|
| R545 | `2f7a2b34eedb9b84dfd60b557cbf8ec288e3c078bdc1beae245b4db9fad108d3` |
| R546 | `a38fb3c6259e27554ab1e29e5110e9307502d2c4bdebe6bad1b04ff79a26ad5a` |
| R547 | `7db4eceff31f4b48a3e5ce285b48e60e79099a26eba431bd89a9513e9f35132d` |
| R548 | `3aac377a5e5349f0df32d882875c6e8e86b2d836a2f93a0f523bc9fdfd2089b6` |
| R549 | `21d15e3467cfed01e204970bdde0bf683305cfd169485a3dd47f2d06828bf9da` |
| R550 | `c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831` |
| R551 | `f1672df00ec7ebd6061269e0c12b255ff63765234b15b5f63af31ea369ffcf8b` |
| R552, local | `5227dea107af6e5682fe4cb7ca270575e04fcce3e700cee9fbbcf0d57c4a8613` |
| R553, local | `e60a3341635e29246117ce71ed77e2f7c9d7bcbe1758b8bfbb83941303274bd2` |
| R554, local | `8fdb642b68a144b7236bda4312001ffd3aa9e757e439be9d521be6ff17a6bc17` |

Only active/inventory.svg is edited. Accepted snapshots and baseline JSON/SVG are retained for provenance and comparisons. Original JSON SHA-256 remains `8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943`.

## Publication choices

Protocols, trial SVGs, path-edit sources, acceptance records, measurement JSONs and cumulative full pair tables are retained. Other derived trial tables can be regenerated from the recorded inputs and sources. Selected reviewed PNGs accompany each step; other generated image pages remain reproducible intermediates. Review notes name exactly which local pages were inspected, whether or not every generated page is duplicated in Git. No truncated image is accepted as a deliverable.

The corrected T001 balanced-sequence sheet is stored as native-pixel pages with a reconstruction script and manifest. Their assembly reproduces the full corrected PNG byte-for-byte, SHA-256 `018ca8683252e1e7fad590ff60d0829b72514d3eaabbdad1fbc031ed4cb67b7e`. This repairs an earlier damaged Git blob and the separately documented presentation-row overlap; see C001.md. No geometric result or adverse experimental condition was removed.

Full final comparator measurements are losslessly published as evidence/comparators/metrics.json.gz (80,096 bytes). Decompression reproduces the 833,897-byte metrics.json exactly, SHA-256 `b51594fbe086825ce991fa5196dae65cda3cd979f34adc471eb17f49760d6f25`. packaging.json records both digests. The comparator runner produces the expanded JSON; summary_figure.py accepts either representation. No numeric value changes through this packaging.

Compact final comparison panels retain both median26 and median36 normalization and the strongest condensed controls, plus proportional sans/serif examples. Full thirteen-state measurements, all optical-size conditions and the eight-page rendering receipts remain available. Omitted full-size PNG pages can be reconstructed with tools/compare_controls.py. Reproduction does not access independent research reserves.

Existing comparator font binaries are external exact-hash inputs; [inputs/README.md](../inputs/README.md) specifies their archive locations, Nimbus provenance and verification. Automatic approval review rejected an attempted Noto comparator-binary upload. It was omitted rather than retried; source/hash and notice remain. No candidate production font was generated or packaged.

C002 preserves its trial SVG, prior protocol, source, two reviews, three corrected comparison/candidate PNGs; the superseded initial-invalid PNG is omitted with exact hash retained after automatic approval review rejected its upload and losslessly compressed valid/initial numerical records. trials/C002/PACKAGING.json identifies exact expanded JSON hashes. The initial four clipped punctuation rows were presentation defects, corrected before adjudication; both valid and invalid evidence remain distinguished. C002 was deferred and did not replace R550.

## Runtime and continuation

Read ../README.md, ../REPORT.md and INDEX.md. Restore exact input bytes before re-rendering. Use the recorded Python/dependency versions. Keep actual600-unit scale, declared origins and advances, and original baselines. Do not rerun baseline conversion over active geometry. Any new geometry proposal needs its own prior hypothesis/conditions, actual comparison and separate accepted commit. Current acceptance remains provisional engineering, with human outcome uncertainty explicit.


## Final byte-level correction

[PUBLICATION_INTEGRITY.md](PUBLICATION_INTEGRITY.md) records restoration of original CRLF bytes in the baseline mapping CSV after the complete remote-file audit found text-publication normalization. All mapping values and authoritative geometry were already unchanged.


## Continuation package

The exact user-approved T007 pair table is now published. New R552/R553 packages were blocked by automatic approval review, including the core SVG/text tree after images were omitted. No retry occurred after that rejection. Local T009 evaluation subsequently accepted R554; approved publication is still required for R552–R554. Separate proposed commits preserve attribution.

Current complete alphabet is figures/R554_alphabet.png; figures/R553_alphabet.png and earlier numbered images are historical. R554_changes.png combines four separately evaluated changes againstR550 in both layouts; individual trial sheets preserve frozenR545 and immediate-parent comparisons. Final full comparator snapshot is trials/T009/comparators, preserving its pre-promotion label and exact geometry equivalence toR554. R553 comparators are an immutable intermediate archive. T006 angularx remains deferred with source, metrics and actual-render reviews.

New publication package includes no font binaries, independent reserves, automated-pipeline changes or immutable-criterion changes. Raw diagnostic tables are machine-generated geometry/coverage observations, not human data or validated observers. Review manifests enumerate opened figures separately from generated schedules.
