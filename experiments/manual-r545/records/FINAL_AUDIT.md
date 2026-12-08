# Final integration audit: R550

## Scope and conclusion

Audited the immutable R545 baseline against accepted R550, with no new geometry experiment, assignment change or active-file edit. R550 passes the scoped geometry-integrity check. Actual rendered evidence shows no new obvious global regression sufficient to reverse the accepted local decisions. This supports carrying R550 forward as a **provisionally improved engineering inventory**, not declaring a mature inventory, human noninferiority or superiority over strong typography.

Review independence is limited: this reviewer checked the parent-managed cumulative artifact separately, but previously developed isolated T002/T004 trials. No trained-reader data were collected. Numerical checks and visual inspection are reported separately below. Machine-readable values are in [FINAL_AUDIT.json](FINAL_AUDIT.json).

## Exact integrity

| Artifact | Verified SHA-256 |
|---|---|
| Original authoritative R545 JSON | `8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943` |
| Editable frozen R545 SVG | `2f7a2b34eedb9b84dfd60b557cbf8ec288e3c078bdc1beae245b4db9fad108d3` |
| Accepted R550 SVG | `c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831` |

Active SVG matched accepted R550 at audit time. Frozen SVG path strings and mapping still match the original JSON. Exactly **g, i, s, t** base path strings differ from frozen R545; the other 32 are byte-identical. All 36 labels and storage-key assignments remain unchanged. SVG definitions contain one explicit black nonzero filled path per base, without per-base transforms or extra primitives. All 26 uppercase bodies reference their corresponding base definition, with one additional rectangle. No separately drawn uppercase body exists.

| Identity | Ink width, before → after | Natural advance | Natural origin | Accepted geometric change |
|---|---:|---:|---:|---|
| g | 348 → 384 | 400 → 436 | 0 → 0 | Horizontal movement of selected curve controls; larger lower cavity, heavier right wall. |
| i | 348 → 300 | 400 → 352 | 0 → 0 | Upright moves left 48 units; stroke thickness and left foot tip retained. |
| s | 348 → 348 | 400 → 400 | 0 → 0 | Four outer waist boundaries reinforced; inner gaps and terminals retained. |
| t | 348 → 300 | 400 → 352 | 0 → −24 | Top-bar ends move inward 24 units each; upright unchanged. |

Every base keeps its original y bounds. Equal-control advances remain 400 and origins remain zero. Reference body remains 600 units; space remains 400 in both layouts; inherited pitch remains 1120. Natural origins/advances are explicitly declared, not inferred by recentering during evaluation.

One scoped native-raster integrity check rendered all 62 identities at 24 px, phase (0.375, 0.25), in each layout. Both layouts had the same 11 differing identities: `g i s t G I S T U X Z`; the other 51 rasters were exactly equal. The very small J marker correction changes its vector rectangle but not this sampled raster. This is a limited rendering check, not a claim of universal equality at all phases. The earlier 1,340-raster import receipt remains [baseline_equivalence.json](baseline_equivalence.json).

## Case mechanism and ownership geometry

All 26 markers obey `x = base xMin + 7.32631578947368` and `width = base ink width − 14.65263157894736`; maximum numerical discrepancy is 1.8e−15 units. Original marker y values and 100-unit thickness remain unchanged. Only G/I/J/T/U/X/Z rectangle values differ from frozen R545. J differs only through true-extrema precision.

In natural layout, every base has exact 26-unit left/right bearings. Markers are inset within the base's horizontal bounds, with 33.326316-unit cell bearings. Therefore all 3,844 ordered pairs of the 62 displayed identities retain 52-unit **horizontal projection** clearance; all 676 uppercase-marker pairs retain 66.652632 units. These are bounding-coordinate measurements, not measured perceptual ownership or minimum Euclidean distance between all outline points. Marker-to-own-body vertical gaps range 74.527–75.5 units. Marker widths range 285.347368–369.347368.

The all-62 comparison and natural uppercase/mixed-case sequences preserve visible base identity and detached case cues at the inspected 18/24 px conditions. Width-following bars avoid the nearly joined repeated-capital roofs exposed by the rejected fixed-width i/t constructions. Narrower I/T/U/X/Z marks have less signal area; no case-error equivalence has been established. Variable marker height and collective overhead grouping remain unresolved perceptual issues.

Equal-400 still has real adverse geometry: g/G's base extends 10 units beyond its cell, and G's marker extends 2.673684 units beyond it. Minimum projected body clearance is 16 units; minimum marker clearance is 30.652632. The inspected equal-440 control gives both predecessor and wider-g candidate the same 440 advance, restoring candidate g-repeat body clearance to 56 units. Natural clearance is 52. Wider g remains individually segmented in the inspected common-440 and natural scenes; equal-400 repeats remain more congested. Neither equal-control choice defines future monospace metrics.

## Balanced width and vertical footprint

Natural equal-weight mean advance changes **392.967468 → 391.300802 units (−0.424123%)**. Mean ink width changes 340.967468 → 339.300802 (−0.488805%). The total 60-unit inventory saving consists of two 48-unit reductions and the paid 36-unit g expansion. No English frequencies enter these calculations. The modest saving is a geometric result under the declared 26-unit bearings; equal-usability efficiency remains unknown.

Base36 y envelope remains −41.7544…713.131, span 754.8854. Full62 remains −41.7544…888, span **929.7544**. At 18 px per 600 reference units, those spans are 22.646562 and 27.892632 px; inherited nominal pitch is 33.6 px. Thus this round makes **no vertical saving**. The inherited pitch is a specimen setting, not justified optimal line spacing.

## Actual visual review and residual issues

This audit opened the [R550 complete chart](../figures/current_alphabet.png), cumulative [contexts](../trials/T004_cumulative_results/contexts.png), [t versus all 36 rivals](../trials/T004_cumulative_results/rivals_t.png), balanced sequence sheet (generated at trials/T004_cumulative_results/balanced_sequences.png; reproduce with tools/evaluate.py), and [wider-g equal400/equal440/natural controls](../trials/T003_cumulative_results/width_controls.png). It also rendered and inspected all 62 frozen/final forms side by side at fixed 24 px, plus natural uppercase and ownership sequences at 18/24 px, using the existing renderer entirely in memory. The image digest and conditions are recorded in the JSON. Existing trial-level phase reviews were reused; the full mass-validation suite was not repeated.

The large balanced sheet was inspected for texture, grouping and visible local changes, not exhaustively certified pair by pair. No assertion is made that every generated triplet, pair diagnostic or possible context received independent visual inspection. These scenes do not measure learned recognition, crowding, visual span or sustained reading.

Residual priorities:

- **Shared structural families remain.** `m/0`, `0/5`, `n/7`, `h/q`, `s/8`, `h/o`, `w/x`, `i/l`, `z/i`, `l/0`, `4/5`, `p/q` and `m/e` remain appropriate human and contextual targets. Inspected primary-size scenes preserve their larger distinguishing structures. That is a reason to avoid unsupported redesign, not evidence that directional confusion or peripheral recognition costs are negligible.
- **g improves partially.** Clear-size lower cavity enlargement survives the cumulative inventory; upper taper remains narrow and lower-right wall is heavier. No new material g/s/i/b/k/w/x ambiguity appears in the reviewed scenes. Its 9% natural-advance increase is an explicit local cost.
- **s gains weight without dimensions.** Reinforced waists remain visible and retain the open central structure. Repeated curved rails still produce a strong collective rhythm; improved native sampling does not settle segmentation or comfort.
- **i/t reductions remain structurally plausible.** Their foot and bilateral top junction remain substantial beside the complete inventory. Optimum widths, orientation-confusion rates and capitalization-area costs remain unmeasured.
- **Counters and vertical burden remain open.** g's taper and 3/5/8 internal spaces merit further scrutiny. Global vertical footprint is unchanged. No blanket counter opening or vertical compression is justified by this audit.
- **Natural spacing is provisional.** Uniform geometric side bearings do not prove good optical spacing. Similar uprights, branches and repeat patterns still form collective textures in dense neutral strings. Punctuation and production font behavior are outside this artifact's implemented scope.
- **Competitor superiority remains unresolved.** Small balanced savings and clearer local features do not demonstrate an advantage over Nimbus Sans Narrow, Roboto Condensed, strong proportional serif/sans faces, monospace controls or compatible constructed scripts at equal reading performance. Existing comparator conditions and limits remain in [the comparator review](../evidence/comparators/REVIEW.md).

Carry R550 forward with these unresolved costs and the original acceptance criteria intact. This audit authorizes no assignment optimization, production font development or new geometry change.
