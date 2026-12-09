# R553 cumulative snapshot versus strong controls

Input `trials/T005/R553_candidate.svg`, SHA256 `e60a3341635e29246117ce71ed77e2f7c9d7bcbe1758b8bfbb83941303274bd2`. This is an intermediate cumulative snapshot; promotion and any subsequent revision are recorded separately. R550 comparison evidence remains unchanged in its original directory.

Readable `summary.json` and `summary.csv` retain all 52 conditions, balanced means/ranges, required-text advances and ink extents, paragraph width, wrapping and vertical measurements. Full per-character and per-line data remain in the reproducible local `metrics.json`; `DATA_MANIFEST.json` records its exact hash. No compressed or reencoded raw table is prepared for publication.

## Change from preceding snapshots

Balanced natural mean advance is 390.467468208 units, compared with R550's 391.300801542 and R545's 392.967468208: reductions of 0.2130% and 0.6362%. Relative to R550, z loses 30 units of ink width and advance; the joined 8 and capped 7 retain their outer bounds and advances. No English-frequency weighting enters this mean. At 14 px the natural advance range is 5.914386–10.173333 px and ink-width range 4.701053–8.960000 px; equal advance remains 9.333333 px. The full 62-form envelope remains 929.7544 units, so these cumulative changes do not reduce maximum vertical footprint.

## Balanced inventory, 14 px reference body

Each base identity contributes equally. Advances are individual unkerned advances; ink widths are true outline extents. Both body normalizations retained. Values are geometry, not reading quality.

| Inventory | Mean advance, median26 | Mean advance, median36 | Mean ink width, median26 | Mean ink width, median36 |
|---|---:|---:|---:|---:|
| R553 equal | 9.333 | 9.333 | 7.898 | 7.898 |
| R553 natural | 9.111 | 9.111 | 7.898 | 7.898 |
| R545 equal | 9.333 | 9.333 | 7.956 | 7.956 |
| R545 natural | 9.169 | 9.169 | 7.956 | 7.956 |
| Nimbus Sans Narrow | 9.490 | 8.272 | 7.951 | 6.930 |
| Roboto Condensed | 10.508 | 8.853 | 8.214 | 6.920 |
| Liberation Sans | 11.833 | 10.190 | 9.944 | 8.563 |
| Liberation Serif | 12.505 | 9.951 | 11.089 | 8.824 |
| Source Serif 4, opsz 8 | 13.657 | 12.268 | 11.963 | 10.746 |
| Source Serif 4, opsz 12 | 13.328 | 11.736 | 11.732 | 10.330 |
| Source Serif 4, opsz 20 | 12.630 | 10.675 | 11.245 | 9.505 |
| DejaVu Sans Mono | 13.207 | 11.349 | 9.926 | 8.529 |
| Elian Bitmap Serif | 20.222 | 12.133 | 15.556 | 9.333 |

## Provisional English paragraph, 14 px reference body

307 characters, 49 spaces; ordinary spelling and current shape mapping preserved. HarfBuzz supplies control shaping, including default kerning/ligatures. Candidate has explicit layout only. All dimensions in px.

| Inventory | Advance median26 | Advance median36 | Lines500 median26/36 | Pitch median26/36 | Nominal height median26/36 |
|---|---:|---:|---:|---:|---:|
| R553 equal | 2865.33 | 2865.33 | 7/7 | 26.13/26.13 | 182.93/182.93 |
| R553 natural | 2819.38 | 2819.38 | 7/7 | 26.13/26.13 | 182.93/182.93 |
| R545 equal | 2865.33 | 2865.33 | 7/7 | 26.13/26.13 | 182.93/182.93 |
| R545 natural | 2857.32 | 2857.32 | 7/7 | 26.13/26.13 | 182.93/182.93 |
| Nimbus Sans Narrow | 2539.73 | 2213.71 | 6/5 | 27.34/23.83 | 164.04/119.15 |
| Roboto Condensed | 2801.70 | 2360.38 | 7/6 | 27.02/22.76 | 189.14/136.59 |
| Liberation Sans | 3174.75 | 2733.90 | 7/6 | 26.78/23.06 | 187.48/138.38 |
| Liberation Serif | 3260.26 | 2594.26 | 7/6 | 30.56/24.31 | 213.89/145.88 |
| Source Serif 4, opsz 8 | 3637.20 | 3267.18 | 9/7 | 32.20/28.93 | 289.84/202.50 |
| Source Serif 4, opsz 12 | 3563.38 | 3137.74 | 8/7 | 32.82/28.90 | 262.56/202.30 |
| Source Serif 4, opsz 20 | 3407.21 | 2879.88 | 8/7 | 34.12/28.84 | 272.98/201.89 |
| DejaVu Sans Mono | 4054.65 | 3484.18 | 9/8 | 25.54/21.94 | 229.83/175.55 |
| Elian Bitmap Serif | 5607.78 | 3364.67 | 13/7 | 38.89/23.33 | 505.56/163.33 |

## Measured strengths and deficits

The following percentages compare current natural layout with each control. Negative means narrower; positive means wider. These two tasks differ: balanced36 ignores provisional English frequency; paragraph width depends on current mapping and spaces.

| Control | Balanced mean difference median26/36 | Paragraph difference median26/36 |
|---|---:|---:|
| Nimbus Sans Narrow | -4.00% / +10.14% | +11.01% / +27.36% |
| Roboto Condensed | -13.30% / +2.91% | +0.63% / +19.45% |
| Liberation Sans | -23.01% / -10.59% | -11.19% / +3.13% |
| Liberation Serif | -27.14% / -8.44% | -13.52% / +8.68% |
| Source Serif 4, opsz 8 | -33.29% / -25.73% | -22.48% / -13.71% |
| Source Serif 4, opsz 12 | -31.64% / -22.37% | -20.88% / -10.15% |
| Source Serif 4, opsz 20 | -27.86% / -14.65% | -17.25% / -2.10% |
| DejaVu Sans Mono | -31.02% / -19.72% | -30.47% / -19.08% |
| Elian Bitmap Serif | -54.95% / -24.91% | -49.72% / -16.21% |

## Scope and reproduction

No equal-performance comparison, trained confusion estimate or reading-speed claim follows. Median26 versus median36 can reverse ordering because their denominators differ, especially for capitals/digits/descenders. Both remain reported. 18 px results and all per-character bounds are retained in metrics.json; figures show 14/18 px, both normalizations, lower/upper/digits plus balanced 36.

Wrapped figures use each source's exact nominal pitch. Each complete paragraph is rendered together with fractional baseline offsets preserved, without independent line snapping or pasted row backgrounds. Exact vector ink extents and nominal blocks are separate. No optical line-pitch optimization occurred.

Source Serif 4 uses original variable outlines at wght 400, opsz 8/12/20 and matching HarfBuzz design coordinates. No font file is generated. Single-character shaping/outline advance disagreement is checked within 1 font unit (HarfBuzz integer advance rounding). Source hashes and axis states appear in inputs.json. This source has no MVAR table; hhea pitch remains fixed across these states.

Dotsies: baseline/Dotsies_2012_specimen.png and baseline/validation_R545_validation_report.md retain the prior letter-only reference. Archived native 307-character advance 1613.38 px at 14 px median26; no fresh binary rendering or digits supplied. Its 485-unit median-letter extent differs from 809-unit full grid. Do not combine this native archive number with present same-vector pipeline as if identically sampled.

Reproduce from the manual experiment root: `python tools/compare_controls.py --svg trials/T005/R553_candidate.svg --output evidence/comparators_R553`, followed by `python evidence/comparators_R553/make_review_artifacts.py`. Inputs remain read-only. `render_summary.json` records 260 frames with zero image-boundary ink and 220 frozen/control receipts identical to the previously reviewed R550 run. Visual review is separately recorded in `REVIEW.md`; exact input and reproduction notes appear in `REPRODUCTION.md`. `PROTOCOL.md` defines comparisons before metrics. No independent reserves or new response data used.

Verified API references: https://fonttools.readthedocs.io/en/latest/ttLib/ttFont.html#getglyphset and https://harfbuzz.github.io/harfbuzz-hb-font.html#hb-font-set-var-coords-design. Existing local source implementations inspected. No new dependencies installed.
