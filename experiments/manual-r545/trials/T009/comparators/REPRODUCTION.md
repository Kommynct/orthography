# T009 comparator reproduction

Exact source: `trials/T009/T009_p_foot.svg`, SHA-256 `5d88ae4148d7f345f7e80025322f027a7bcc26654475798dfcbaf51a09a6b710`. Preserve the original trial labels and source hash. [PROMOTION.json](../PROMOTION.json) records subsequent local acceptance as R554, accepted SHA-256 `8fdb642b68a144b7236bda4312001ffd3aa9e757e439be9d521be6ff17a6bc17`, with unchanged geometry/layout and 248 identical native promotion checks. No comparator rerender is needed for revision/title metadata alone. All commands run from the manual experiment root and write only this comparator directory.

```sh
python tools/compare_controls.py --svg trials/T009/T009_p_foot.svg --output trials/T009/comparators
```

```sh
python evidence/comparators_R553/make_review_artifacts.py --directory trials/T009/comparators
```

```sh
python trials/T009/comparators/record_parent_delta.py
```

The first command regenerates raw metrics, eight full sheets, source records and all render receipts. Its numerical REPORT template is supplemented here with reviewed snapshot interpretation. The second reuses the verified R553 postprocessor without modification, producing readable 52-condition summaries and exact native-pixel panel crops. It does not resize, fit or rerender glyphs. The third records immediate-parent differences and verifies all 220 frozen/control receipts against R553. When the promotion record is present, it also verifies the accepted SVG's rendering geometry and layout tree against the measured trial, excluding nonrendering metadata, and writes `promotion_check.json`. The postprocessor separately checks control receipts against R550.

`inputs.json` records the shared comparator-tool hash, source SVG/binary hashes, all Source Serif4 axis coordinates, required specimen, paragraph hash and phase. Fonts remain external inputs described in [inputs/README.md](../../../inputs/README.md); no font binary is copied or uploaded. Use the existing environment and assets. No new dependencies or production font are created. Dotsies remains archival only.

`summary.json` and `summary.csv` retain all52 numerical conditions: balanced means/ranges, required lower/upper/digit/balanced-text bounds and advances, paragraph width,500 px wrap count, maximum wrapped advance, space contribution, pitch, nominal block and actual ink envelope. They omit only per-character arrays and individual wrapped-line text/bounds; no retained value changes. Full raw `metrics.json` and `render_receipts.json` remain local and reproducible. `DATA_MANIFEST.json` preserves exact hashes and byte counts; `render_summary.json` preserves rendering integrity results.

`compact_specimens_14.png`, `compact_specimens_18.png` and `compact_prose_14.png` show the trial, frozen R545, Nimbus and Roboto under both normalizations. The complete full sheets and REPORT retain every other control. `review_current_*` panels support changed-state inspection, and `panels.json` records dimensions, selected states and hashes. Figures can be displayed at a different size by a viewer; reported pixel sizes refer to saved native rasters.

This is local work only. No shared rendering tool, active geometry, prior comparator snapshot or Git state is mutated by these commands; no upload is attempted.
