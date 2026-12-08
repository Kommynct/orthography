# Comparator visual review

Reviewed input: R550, SVG SHA-256 `c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831`.

## Coverage

Inspected all eight complete specimen and paragraph sheets at 14 and 18 px, under median26 and median36. Original full-sheet inspection used R547; after the R548 and final R550 reruns, reinspected every changed current panel at native output dimensions. Control outlines and control wrapping remained unchanged, as did the normalization rules and raster renderer. Candidate line breaks reflect its updated declared advances. Review crops were temporary inspection aids; published sheets retain their original direct vector renders.

All required lowercase, uppercase and digit rows appear. Balanced rows contain all 36 identities. Elian's substantially wider capitals remain inside the panels. Source Serif 4 optical states show the expected visible differences in proportions and stroke detail; they are separate outline and shaping instances, not resized copies. No visible missing-glyph boxes, clipped digit rows, clipped case bars or collisions with sheet labels were found. All 260 render receipts also report no image-boundary ink. Paragraphs retain complete final lines and original word order.

## Findings

R550 combines the narrower `i` foot and `t` bar with a wider `g` counter, preserving equal-advance controls. Mean balanced natural advance falls from R545's 9.169240925 to 9.130352036 px at the 14 px reference body, a 0.4241% reduction. Corresponding mean advance in source units is 392.9674682082→391.3008015416. Equal advance remains 9.333 px. Natural paragraph width falls 2857.32→2820.08 px, a mapping-dependent result. These are geometric measurements, not human performance effects.

Condensed Latin remains a serious control. R550 natural mean advance is 3.79% below Nimbus Sans Narrow under median26, but 10.38% above under median36. Roboto Condensed similarly changes from a 13.11% R550 advantage to a 3.13% deficit. The corresponding required sequences and paragraph sheets retain both outcomes. No favorable normalization was selected.

R550 remains narrower in balanced advance than both Liberation faces, all three Source Serif 4 states, DejaVu Sans Mono and the supplied Elian implementation under both normalizations. This does not establish their relative usable reading sizes. The specimen sheets show the different extents, stroke structures and capitalization mechanisms that scalar body normalization cannot equalize.

Provisional English paragraph width remains greater than Nimbus by 11.04%/27.39% and Roboto by 0.66%/19.48% under median26/36. At 14 px, natural R550 uses 7 lines in the 500 px viewport; Nimbus uses 6 or 5 and Roboto 7 or 6. R550's inherited nominal pitch is 26.13 px, compared with Nimbus 27.34/23.83 and Roboto 27.02/22.76. Natural R550 therefore has no demonstrated horizontal or vertical advantage over the strongest condensed control in these current prose specimens. Word-space width and provisional mapping contribute to this result; they were measured without optimization.

R550's similar-height inventory produces many nearby vertical strokes and repeated local motifs in prose. Current overlines are clear at these rendered sizes but create a dense additional horizontal band in all-capital strings. These observations motivate the separately recorded neighbor and capitalization work; they do not justify claims of trained reading speed or comfort. Latin familiarity cannot be numerically subtracted from inspection.

## Limits

These comparisons use one common direct vector coverage renderer, with declared fractional phase, physical scale, advances and baselines. They do not reproduce each font's native hinting or every display stack. Source nominal line metrics are retained, not optimized for reading. Median26 and median36 measure outline bodies, not equal performance. Dotsies remains an archived, letter-only compactness reference and supplies no new render in this run. No human-quality ranking, recognition probabilities or reading-speed estimate was calculated.

Re-run `python tools/compare_controls.py --svg active/inventory.svg` after any accepted SVG change. A new input hash requires renewed inspection of changed panels; this review applies only to the hash above.
