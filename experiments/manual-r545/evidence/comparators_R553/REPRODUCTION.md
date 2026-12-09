# R553 comparator reproduction

Run from the manual experiment root. Exact input: `trials/T005/R553_candidate.svg`, SHA-256 `e60a3341635e29246117ce71ed77e2f7c9d7bcbe1758b8bfbb83941303274bd2`. This directory preserves an intermediate snapshot independently of later accepted geometry. No active SVG or shared rendering tool was changed for this run.

```sh
python tools/compare_controls.py --svg trials/T005/R553_candidate.svg --output evidence/comparators_R553
```

```sh
python evidence/comparators_R553/make_review_artifacts.py
```

The first command creates raw metrics, input records, eight full sheets and all render receipts. It regenerates the numerical REPORT template; the interpretation and snapshot-specific additions in this directory are editorial review records. The second command derives readable 52-condition summaries, render summaries and native-pixel comparison panels. It does not rerender, fit or resize glyphs. Full-source sheets remain the canonical renders; compact panels preserve their pixels and original line placement inside each panel.

`inputs.json` records the comparator-tool hash, every source binary hash, all Source Serif 4 axis states, input SVGs, specimen text and paragraph hash. Comparator binaries are external inputs described in [inputs/README.md](../../inputs/README.md); none is copied into this evidence directory or uploaded. Use the existing verified environment and inputs; no new package installation is needed. Source Serif 4 instances use outlines and matching shaping coordinates without writing font binaries. Dotsies is archival reference only.

## Readable records and local raw data

- `summary.json` and `summary.csv`: all 52 conditions, including balanced means/ranges, exact required-text advances and ink bounds, paragraph width, 500 px wrap count, maximum wrapped advance, space contribution, nominal pitch/block and actual wrapped ink envelope. They omit per-character arrays and individual wrapped-line text/bounds; no retained numerical value is changed.
- `render_summary.json`: 260 frames, zero boundary ink, all 220 frozen/control receipts equal to the earlier reviewed R550 run, and counts by full sheet.
- `DATA_MANIFEST.json`: exact raw-data hash and byte count, readable artifact hashes and explicit omissions. Full `metrics.json` and `render_receipts.json` remain local and reproducible. No compressed or reencoded raw table is prepared for publication.
- `panels.json`: native compact-panel dimensions, selected identities, conditions and hashes. Primary compact panels show R553 natural, frozen R545 natural, Nimbus and Roboto under both normalizations. The full REPORT and source sheets retain the complete control roster; panel selection does not replace those results.

For a later independently authorized snapshot, render to a new directory with `--output`; preserve this directory. The postprocessor can target the new output using `--directory` and obtains the displayed revision from its metrics. Inspect new current panels before writing the new visual review. It continues checking unchanged control receipts against the reviewed R550 archive.

```sh
python evidence/comparators_R553/make_review_artifacts.py --directory evidence/comparators_R553
```
