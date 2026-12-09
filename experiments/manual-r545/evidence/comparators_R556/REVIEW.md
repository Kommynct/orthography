# R556 comparator visual and numerical review

Source `accepted/R556.svg`, SHA-256 `481b8c47420c63a7ff26703c3722706fc880aed01c5e097c3b983ce8b5a3e0b2`. Protocol and confirmed source receipt preceded rendering. Geometry adoption remains documented in its separate trials; this snapshot checks cumulative comparison integrity.

## Actual inspection

Inspected all four `review_current_*` panels: required lower/upper/digits/balanced36 and paragraphs at14/18px, equal/natural, both normalizations. Current rows retain their glyphs and complete line ends. No clipping, missing case/digit row or new conspicuous paragraph collision was observed. Declared baseline and raster phase remain; no independent per-glyph fitting occurs.

Inspected `compact_specimens_14.png`, `compact_specimens_18.png` and `compact_prose_14.png`, each retaining both normalizations and current/frozen/Nimbus/Roboto. The modest cumulative width reduction is visible, while the shared stem texture and strong uppercase overline rhythm remain. This is a qualitative observation, not a reading-rate or confusion estimate.

Inspected both `selected_controls_*_18.png` sheets. Their seven states include current natural, frozen natural, Nimbus Sans Narrow, Roboto Condensed, Liberation Sans/Serif and Source Serif4 opsz20. Each shows required lowercase, uppercase, digits and all36 forms. Selection changes presentation only; full13-state evidence retains Source Serif optical sizes8/12 and monospace/Elian controls.

Inspected complete `prose_median26_18.png` and `prose_median36_18.png`, including all13 states. Word wrapping, descenders and final paragraph lines remain visible; no panel overlap was observed. Source Serif optical-size differences and Elian's large normalization sensitivity remain exposed. The other unchanged-control frames reuse verified byte-identical receipts from previously reviewed snapshots; they are not described as newly inspected here.

## Comparative result and limits

Balanced natural mean is388.800801542units,1.0603% below R545. Against Nimbus, it is4.41% narrower under median26 but9.67% wider under median36. Against Roboto, it is13.67% narrower under median26 but2.47% wider under median36. Current balanced widths remain below the other tested controls in both normalizations.

Conditional paragraph width remains10.38%/26.63% above Nimbus and0.06%/18.76% above Roboto for median26/36. Median36 paragraph width also remains above Liberation Sans/Serif by2.54%/8.06%, despite narrower balanced means. This discrepancy is retained rather than attributed to a guaranteed future assignment gain. Current space is400units, and provisional mapping and advances materially affect paragraph totals.

At14px, current full62 ink height is21.694269333px. Nimbus is21.803091945/19.004255319px; Roboto22.449537595/18.913279133px under median26/36. Current vertical envelope and1120-unit pitch remain unchanged. Nominal paragraph heights and actual ink extents are separate; neither describes optimized line spacing or equal reading usability.

No case mechanism was changed here; deferred C002/C003 are absent. R554→R556 h geometry has unchanged dimensional bounds; r alone changes width. Native results retain every adverse normalization. Dotsies remains the documented archival letter-only reference, outside this same-renderer comparison. No superiority in speed, accuracy, comprehension, comfort or sustained reading is demonstrated.

## Integrity

All260 full-run frames and56 selected-presentation frames have zero boundary ink. All220 noncurrent frame receipts match R550 and T009/R554; all44 noncurrent metric conditions match T009/R554. All17 PNGs decode. Eleven images were actually inspected as listed above. Source hashes, unchanged controls, readable52-condition summaries and exact parent differences are reproducible without shared-tool modifications.
