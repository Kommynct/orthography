# R556 versus strong controls

Accepted input `accepted/R556.svg`, SHA-256 `481b8c47420c63a7ff26703c3722706fc880aed01c5e097c3b983ce8b5a3e0b2`. This final snapshot repeats the prior protocol:13 states,52 conditions,14/18px, both median26/36. It preserves the earlier R550, R553 and T009/R554 archives. No assignment, spacing or comparison-rule changes occurred.

`summary.json` and `summary.csv` retain all52 conditions in readable form. `metrics.json` retains per-character and per-wrapped-line detail. `inputs.json` records source hashes and optical-size coordinates; `DATA_MANIFEST.json` records data hashes. Native images and measured dimensions do not establish trained-human reading superiority.

## Change from R554 and frozen R545

Compared with the verified T009/R554 snapshot, h and r paths change; only r changes measured bounds/advance. Its ink width falls348→318 units and natural advance400→370. The h outline change preserves its measured bounds. Balanced natural mean advance becomes **388.800801542 units**,0.2139% below R554 and1.0603% below frozen R545. At14px the mean is9.072018703px; range5.914385867–10.173333333px. Mean ink width is7.858685369px, range4.701052533–8.960000000px. Equal advances stay400units.

The provisional307-character paragraph becomes2803.282021060px at14px,9.80px shorter than R554 and54.04px shorter than R545. Fourteen currently r-labeled occurrences explain the9.80px reduction; this mapping-dependent observation did not select geometry. At18px the paragraph is3604.219741363px,12.60px shorter than R554. Wrapping remains7/8 lines at14/18px, nominal block182.933333333/268.800000000px, actual ink174.326390000/257.733930000px. Full62 ink height remains929.7544units and pitch1120units. No vertical or wrap-count improvement is claimed. `relative_to_R554.json` preserves exact differences.

## Balanced inventory, 14 px reference body

Each base identity contributes equally. Advances are individual unkerned advances; ink widths are true outline extents. Both body normalizations retained. Values are geometry, not reading quality.

| Inventory | Mean advance, median26 | Mean advance, median36 | Mean ink width, median26 | Mean ink width, median36 |
|---|---:|---:|---:|---:|
| R556 equal | 9.333 | 9.333 | 7.859 | 7.859 |
| R556 natural | 9.072 | 9.072 | 7.859 | 7.859 |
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
| R556 equal | 2865.33 | 2865.33 | 7/7 | 26.13/26.13 | 182.93/182.93 |
| R556 natural | 2803.28 | 2803.28 | 7/7 | 26.13/26.13 | 182.93/182.93 |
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
| Nimbus Sans Narrow | -4.41% / +9.67% | +10.38% / +26.63% |
| Roboto Condensed | -13.67% / +2.47% | +0.06% / +18.76% |
| Liberation Sans | -23.33% / -10.97% | -11.70% / +2.54% |
| Liberation Serif | -27.45% / -8.83% | -14.02% / +8.06% |
| Source Serif 4, opsz 8 | -33.57% / -26.05% | -22.93% / -14.20% |
| Source Serif 4, opsz 12 | -31.93% / -22.70% | -21.33% / -10.66% |
| Source Serif 4, opsz 20 | -28.17% / -15.02% | -17.73% / -2.66% |
| DejaVu Sans Mono | -31.31% / -20.06% | -30.86% / -19.54% |
| Elian Bitmap Serif | -55.14% / -25.23% | -50.01% / -16.68% |

## Scope and reproduction

No equal-performance comparison, trained confusion estimate or reading-speed claim follows. Median26 versus median36 can reverse ordering because their denominators differ, especially for capitals/digits/descenders. Both remain reported. 18 px results and all per-character bounds are retained in metrics.json; figures show 14/18 px, both normalizations, lower/upper/digits plus balanced 36.

Wrapped figures use each source's exact nominal pitch. Each complete paragraph is rendered together with fractional baseline offsets preserved, without independent line snapping or pasted row backgrounds. Exact vector ink extents and nominal blocks are separate. No optical line-pitch optimization occurred.

Source Serif 4 uses original variable outlines at wght 400, opsz 8/12/20 and matching HarfBuzz design coordinates. No font file is generated. Single-character shaping/outline advance disagreement is checked within 1 font unit (HarfBuzz integer advance rounding). Source hashes and axis states appear in inputs.json. This source has no MVAR table; hhea pitch remains fixed across these states.

Dotsies: baseline/Dotsies_2012_specimen.png and baseline/validation_R545_validation_report.md retain the prior letter-only reference. Archived native 307-character advance 1613.38 px at 14 px median26; no fresh binary rendering or digits supplied. Its 485-unit median-letter extent differs from 809-unit full grid. Do not combine this native archive number with present same-vector pipeline as if identically sampled.

Reproduce from the manual experiment root: `python -B tools/compare_controls.py --svg accepted/R556.svg --output evidence/comparators_R556`, then the two presentation/check commands in `REPRODUCTION.md`. `PROTOCOL.md` preceded results; `SNAPSHOT.json` records confirmed source and tool hashes before the run. Inputs remain read-only. No independent reserves, new response data or dependencies used.

All260 full-run frame receipts have zero boundary ink. All220 frozen/control receipts match both reviewed R550 and T009/R554 snapshots exactly; all44 noncurrent metric conditions also match T009/R554. The selected seven-state18px presentation uses the same `specimen_figure` function under both normalizations, adding56 zero-boundary frames without altering full-roster data. `REVIEW.md` records actual image inspection. No active/shared file, Git or upload mutation was performed.

Verified API references: https://fonttools.readthedocs.io/en/latest/ttLib/ttFont.html#getglyphset and https://harfbuzz.github.io/harfbuzz-hb-font.html#hb-font-set-var-coords-design. Existing local source implementations inspected. No new dependencies installed.
