# T009 p-foot trial versus strong controls

Input `trials/T009/T009_p_foot.svg`, SHA256 `5d88ae4148d7f345f7e80025322f027a7bcc26654475798dfcbaf51a09a6b710`. **Unaccepted T009 trial at the time of this comparison; no R554 designation or human-performance claim.** This local snapshot preserves the separate R550 and R553 archives.

**Subsequent promotion:** the measured geometry was accepted locally as **R554**, accepted SVG SHA-256 `8fdb642b68a144b7236bda4312001ffd3aa9e757e439be9d521be6ff17a6bc17`. [PROMOTION.json](../PROMOTION.json) records 248 identical native promotion checks across all 62 forms, equal/natural, 18/24 px at phase(.375,.25). The local [structural check](promotion_check.json) verifies unchanged geometry/layout against the accepted file. Root records revision/title metadata as the only change. Original T009 figure labels, source hashes and numerical records are retained; no rerender was performed for the name change.

Readable `summary.json` and `summary.csv` retain all 52 conditions, including balanced means/ranges, required-text advances and ink extents, paragraph width, wrapping and footprint. Full per-character and per-line data remain in local `metrics.json`; `DATA_MANIFEST.json` records its exact hash. Source hashes and Source Serif axis states remain in `inputs.json`.

## Change from R553 and frozen R545

The p foot loses 30 units of ink width: 348→318 units; its provisional natural advance changes 400→370. Balanced natural mean advance becomes 389.634134875 units, 0.2134% below R553 and 0.8482% below R545. At 14 px the mean is 9.091463147 px and the unchanged range is 5.914385867–10.173333333 px. Equal advances stay at 400 units. Full 62-form envelope remains 929.7544 units; pitch stays 1120 units.

The provisional paragraph is 6.30 px shorter than R553 at 14 px, reflecting nine currently p-labeled occurrences. It still wraps to seven lines with unchanged nominal and actual ink height. This frequency-dependent result did not set the geometry or acceptance criterion. The balanced inventory reduction is the assignment-independent width result. Exact differences from the immediate parent appear in `relative_to_R553.json`.

## Balanced inventory, 14 px reference body

Each base identity contributes equally. Advances are individual unkerned advances; ink widths are true outline extents. Both body normalizations retained. Values are geometry, not reading quality.

| Inventory | Mean advance, median26 | Mean advance, median36 | Mean ink width, median26 | Mean ink width, median36 |
|---|---:|---:|---:|---:|
| T009 p foot trial equal | 9.333 | 9.333 | 7.878 | 7.878 |
| T009 p foot trial natural | 9.091 | 9.091 | 7.878 | 7.878 |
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
| T009 p foot trial equal | 2865.33 | 2865.33 | 7/7 | 26.13/26.13 | 182.93/182.93 |
| T009 p foot trial natural | 2813.08 | 2813.08 | 7/7 | 26.13/26.13 | 182.93/182.93 |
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
| Nimbus Sans Narrow | -4.20% / +9.91% | +10.76% / +27.08% |
| Roboto Condensed | -13.48% / +2.69% | +0.41% / +19.18% |
| Liberation Sans | -23.17% / -10.78% | -11.39% / +2.90% |
| Liberation Serif | -27.30% / -8.64% | -13.72% / +8.43% |
| Source Serif 4, opsz 8 | -33.43% / -25.89% | -22.66% / -13.90% |
| Source Serif 4, opsz 12 | -31.79% / -22.53% | -21.06% / -10.35% |
| Source Serif 4, opsz 20 | -28.02% / -14.83% | -17.44% / -2.32% |
| DejaVu Sans Mono | -31.16% / -19.89% | -30.62% / -19.26% |
| Elian Bitmap Serif | -55.04% / -25.07% | -49.84% / -16.39% |

## Scope and reproduction

No equal-performance comparison, trained confusion estimate or reading-speed claim follows. Median26 versus median36 can reverse ordering because their denominators differ, especially for capitals/digits/descenders. Both remain reported. 18 px results and all per-character bounds are retained in metrics.json; figures show 14/18 px, both normalizations, lower/upper/digits plus balanced 36.

Wrapped figures use each source's exact nominal pitch. Each complete paragraph is rendered together with fractional baseline offsets preserved, without independent line snapping or pasted row backgrounds. Exact vector ink extents and nominal blocks are separate. No optical line-pitch optimization occurred.

Source Serif 4 uses original variable outlines at wght 400, opsz 8/12/20 and matching HarfBuzz design coordinates. No font file is generated. Single-character shaping/outline advance disagreement is checked within 1 font unit (HarfBuzz integer advance rounding). Source hashes and axis states appear in inputs.json. This source has no MVAR table; hhea pitch remains fixed across these states.

Dotsies: baseline/Dotsies_2012_specimen.png and baseline/validation_R545_validation_report.md retain the prior letter-only reference. Archived native 307-character advance 1613.38 px at 14 px median26; no fresh binary rendering or digits supplied. Its 485-unit median-letter extent differs from 809-unit full grid. Do not combine this native archive number with present same-vector pipeline as if identically sampled.

Reproduce from the manual experiment root: `python tools/compare_controls.py --svg trials/T009/T009_p_foot.svg --output trials/T009/comparators`, then run the commands in `REPRODUCTION.md` for readable summaries and native-pixel panels. Inputs remain read-only. All 260 frame receipts have zero image-boundary ink; all 220 frozen/control receipts match both the R550 and R553 runs exactly. Visual inspection is recorded in `REVIEW.md`. `PROTOCOL.md` preserves the existing comparison conditions before this run. No independent reserves or new response data used. All work remains local; no Git or upload action was attempted.

Verified API references: https://fonttools.readthedocs.io/en/latest/ttLib/ttFont.html#getglyphset and https://harfbuzz.github.io/harfbuzz-hb-font.html#hb-font-set-var-coords-design. Existing local source implementations inspected. No new dependencies installed.
