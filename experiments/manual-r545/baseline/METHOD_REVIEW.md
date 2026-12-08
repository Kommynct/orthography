# Independent method review

Review date: 2026-12-08. Scope: read-only review of `validation_code/vector_fixture.py`, `validation_code/optical_audit.py`, and frozen `optical/PROTOCOL.json`, with focused executable checks for concrete clipping and topology risks. Reviewer made no changes to rendering or scoring code, candidate inputs, mapping, spacing, protocol, repository or reserves. This is software/method review, not independent human perceptual evidence.

## Result and limits

After corrections documented below, the inspected implementation preserves the frozen vector fixture, actual common baselines, native advances and two declared body-height normalizations. It calculates finite geometric/rendering relationships and unvalidated optical diagnostics. No reviewed calculation establishes human discrimination, reading speed, segmentation, fatigue, comprehension, critical print size or noninferiority.

The reviewer independently checked code paths and focused mathematical invariants. Reusing the same supplied geometry and new renderer does not create independent stimulus provenance, independent human outcomes or a qualified observer. Optical shortlists are exposed development material.

## Checks supported by inspection

- Candidate mapping is read from `variant.mapping` in the frozen JSON. All 36 bases receive the same 400-unit advance. Space also receives 400. No shape substitution, mapping optimization, partition change or font construction occurs.
- Base paths are exact stored SVG paths. BoundsPen supplies true curve bounds; ControlBoundsPen supplies control bounds. The two must not be substituted. Uppercase adds the exact archived rectangle to the unchanged corresponding base. Body-to-SVG checks cover all bases and uppercase bodies.
- Uppercase rectangle coordinates come from the retained SVG, not a newly optimized reconstruction. Their precise positions reflect the historical construction; a new rectangle derived only from continuous true-curve height could differ from the historical rounded construction.
- Scaling is one scalar per inventory and condition: requested median body height divided by median26 or median36. No per-glyph resizing, recentering, ink-area equalization, contrast normalization or fitted registration appears in pair scoring.
- Rendering uses filled outlines and native matplotlib Agg coverage, with declared Gaussian filtering. It does not claim platform-hinted font pixels. Comparator sequences use existing font outlines and HarfBuzz shaping, including native proportional advances and default shaping. Candidate advances remain fixed.
- Pair rasters share the same origin and actual baseline within every condition. Optical distances integrate raw coverage differences in square millimetres. They are not probabilities, readability indices or human thresholds. Zero distance only proves raster equality in that precise condition; positive distance does not prove a reader can discriminate.
- Transform diagnostics use one inventory-wide reference center. They do not align each glyph to a different center. Consequently, results concern those exact registered transformations; they do not exhaust every possible relative placement of reflected or rotated shapes.
- Balanced procedural strings give each base equal frequency. They do not exhaust neighbors, contexts, lengths, peripheral locations or lexical patterns. The named English/risk strings remain conditional on the current mapping and partition.
- Three topology thresholds were declared before scoring. Binary components, holes and blank columns describe the raster at those thresholds, not a visibility threshold or unrestricted segmentation performance. Hole counts can vary nonlinearly with antialiasing, sampling phase, blur and threshold.

## Coverage accounting

The 62-form loop enumerates all `62 choose 2 = 1,891` unordered pairs per inventory, normalization and condition. The 36-base subset contains `36 choose 2 = 630` pairs.

| Pair subset | Count per condition |
|---|---:|
| Lowercase/lowercase | 325 |
| Base letter/digit | 260 |
| Digit/digit | 45 |
| Same-identity lowercase/uppercase | 26 |
| Other lowercase/uppercase | 650 |
| Uppercase/digit | 260 |
| Uppercase/uppercase | 325 |
| Total | 1,891 |

Eight conditions and two normalizations produce 30,256 R545 full-form pair-condition rows, including 10,080 base-pair rows. R545 median26 and median36 are equal, so the duplicated normalizations provide no independent condition. Counts are rendering coverage, not numbers of human observations. Transform coverage is 36 × 35 ordered different-identity comparisons × 4 transformations × 2 normalizations, or 10,080 rows per inventory.

## Issues found and corrections verified

| Issue | Consequence before correction | Reviewed status |
|---|---|---|
| Uppercase control bounds were assigned true bounds | Metadata understated curve-control protrusions, although rendered paths were correct | Corrected: union of actual body control bounds with the bar. |
| SVG case geometry lacked a full frozen digest guard | JSON stayed frozen while an altered bar y/width could theoretically pass only inset/thickness checks | Corrected: exact SVG SHA-256 enforced at initialization and completion. |
| Missing comparator files were silently skipped | Roster could appear more complete than actual loaded inputs | Corrected: each requested external input receives loaded/hash or unavailable/reason status. |
| Specimen canvas was fixed at 1,120 × 42 pixels | Tall SGA and Elian specimens clipped; Elian median26 uppercase also exceeded horizontal canvas | Corrected: one ample common canvas/baseline is derived from all displayed inventories' extents and advances, with an ink-boundary assertion. No individual inventory is fitted to the canvas. |
| Background holes were filled with 4-connectivity but counted using 8-connectivity | Diagonally touching holes could be merged, changing image-topology counts | Corrected: background holes counted with 4-connectivity; foreground components retain 8-connectivity. Thresholds unchanged. |

The clipping issue was concrete. In the original 1,120 × 42 canvas, Elian median26 uppercase extended to x = 1,238.375 pixels, and its lowercase rose 9.75 pixels above the canvas. SGA median26 uppercase rose 4.079 pixels above the canvas. These were rendering-fixture errors, not evidence of poor glyph geometry. Corrections retain the same physical scale and shared alignment.

The topology issue was also concrete. For example, the R545 form currently labeled `g` at 14 pixels clear and threshold 0.25 had two 4-connected holes but one 8-connected merged region. Other differences occurred for `g` and `8` at additional predeclared scales/phases/thresholds. No threshold was selected after seeing those differences. These observations are not claims about perceived enclosure or letter confusion.

## Focused executable checks

Exact transformed outline extents were checked for every 62-form pair cell across 16 loaded inventories, two normalizations and all eight conditions. No outline crossed a pair canvas boundary. Minimum margin was 3.719 pixels at the declared 96-ppi scale. All four transformation canvases were also checked for all bases and inventories; no exact outline clipping was found.

Repaired required-text specimen geometry was recomputed independently from native shaped paths. Median36 uses a common 767 × 58-pixel line canvas, origin 6.375 and baseline 42.25; minimum exact margin exceeds 6 pixels. Median26 uses 1,255 × 68, origin 6.375 and baseline 51.25; minimum exact margin also exceeds 6 pixels. These are line-canvas dimensions, not prose advances or proof of equal readability.

One tiny remaining raster boundary observation was reported and quantified: Source Serif 4 `j` at median26, body14, sigma1 has a 4.309-pixel left outline margin while the Gaussian kernel has a 5-pixel support. Rendering with 16 extra pixels on every side produced exactly identical coverage inside the original canvas (maximum difference 0). The omitted tail totals 0.000001271 coverage-pixels, or **0.0000000889755 mm²**, against 3.65889354 mm² total coverage. Maximum omitted pixel coverage is 0.0000004237734. This bounds the extra raw L1 contribution attributable to this form; it is neither a probability nor human uncertainty. R545 and exact outlines are unaffected. The numerical result is retained in `blur_boundary_check.json`; no broad rerun was warranted for this explicitly unvalidated optical diagnostic. Other condition minima exceed their Gaussian support, apart from antialias coverage conservatively extending an additional edge pixel.

## Fixture and reviewed code identities

- R545 JSON: `8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943`.
- Case SVG: `b271c3def71c2ea1f0c3b2204aaac9cca3be79e74b710a511ecdf45716335331`.
- Frozen protocol: `1d944bd801bccd98424317f4cc7fbd0fd97c8513d5e8c7df94abc961030bfdb1`.
- Renderer inspected after corrections: `84f0e078c0ccbcd9f81ad8cee9dd8c489e66f446a831d0c3f3737ac938d42b4f`.
- Optical code inspected after the five corrections: `ca3979e218201f5e4c88f6186461ca7034b2ad5c18af068e836d850e8d1c9ef4`.

Initial reviewed code identities, retained for change provenance: renderer `79a11c2aadae09ff9621ba1817a7590aa348d54c3441156da311a3be1e2a9e68`; optical code `9f44622a98cd23fa30978a70ec4a25a80b7b2a48ded486fc071d6f052bf5b1c7`. Final execution receipts should identify any subsequent correction and regenerated artifacts. The original protocol digest remained unchanged throughout this review.
