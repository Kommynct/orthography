# Generic capitalization: six rendered mechanisms

**Decision:** retain the frozen R545 overline as the comparison control. Keep the short overline and dot as unresolved candidates. Do not change accepted base shapes or adopt a new case system from this screen. The alternatives expose specific tradeoffs; none establishes a simultaneous case-recognition, identity-recognition and footprint improvement.

## Reproduction and source boundary

`render_case.py --bundle PATH/TO/R545_validation --output PATH/TO/THIS_DIRECTORY` reads exact archived geometry and case rectangles through the verified archived `vector_fixture.py`. No candidate font is built. `PROTOCOL.md` was written before the comparative renders. `results.json` contains per-glyph geometry,26 lower/uppercase comparisons at two sizes/two phases for each mechanism, exact specimen advances and runtime versions. Added coverage is a raster measurement, not a detection probability. The final code adds the already-declared overhang/gap measurements to the receipt; it does not alter the rendered designs.

All six complete inventory pages and `case_comparison.png` were visually inspected. Native rows are18px and14px frozen600-unit median body, with14px/sigma0.65 supplementary stress. Labels identify the provisional mapping. Both equal400 and natural layouts are retained. Natural layout uses true base width+52units and translates the entire body/mark pair by26−xMin; case is not granted extra spacing. Punctuation comes from exact Noto Sans outlines, scaled600/median26 and using native relative advances. This is an interaction fixture, not finished fallback composition.

## Measured geometry

All maxima concern the26 uppercase identities. Repeat gap is horizontal clearance between marker bounds in same-identity repetition, under provisional natural layout. It is not minimum Euclidean stroke clearance. Top is relative to the existing y0 baseline. Added-ink means18px/phase(.375,.25) positive grayscale coverage area, averaged over26 case pairs. Scale changes pixels both positively and negatively, so its value is **net** added coverage.

| Mechanism | Highest cap top,units | Top above own base,units | Natural repeat marker gap,units | Mean added coverage,px² |
|---|---:|---:|---:|---:|
| Frozen full overline |888|174.527–175.500|25.046–66.653|30.042|
| Common-height full bar |888|174.869–359.930|25.046–66.653|30.039|
| Short centered bar160×80 |868.131|155|198.393–240|11.528|
| Centered dot,d110 |898.131|185|248.393–290|8.540|
| Full bar with60-unit bridge |888|174.527–175.500|8.523–66.653|34.562|
| Vertical scale1.15 |820.101|79.211–106.970|No marker|10.820 net|

Every mode preserves horizontal advances. Required uppercase specimen advances380.620402px at18px under natural layout; scale and marker placement do not receive width credit. Short bar saves19.869units in maximum top extent,0.596px at18px body. Dot is10.131units taller than frozen case. Vertical scaling reduces maximum top by67.899units,2.037px at18px, while changing all uppercase body proportions.

The original full bar's natural repeated-marker gap can shrink below the frozen equal400 value66.653units; the measured minimum25.046units is0.584px at14px body. This illustrates why transferring a fixed-width case bar unchanged into variable natural widths deserves separate evaluation. It does not show that readers actually merge the bars.

## Visual observations and decisions

**Frozen overline — retain as control.** Mark remains broad and conspicuous in the inspected mixed-case rows. Repetition creates strong horizontal texture. In natural spacing, marker clearance becomes small on narrower bodies; ownership remains an unmeasured concern. No base geometry is changed.

**Common-height overline — do not promote.** It makes a straight top line but leaves marks visibly farther from short forms such as e/r. Maximum inventory top does not decrease. This introduces distance/ownership costs without a measured footprint gain. A common cap line is not automatically a useful case code.

**Short overline — retain as unresolved candidate.**18px and14px clear rows show individual capital markers separated by visibly larger blank intervals. Base outlines remain unchanged; all-uppercase runs create less of a rail. The155-unit added height is slightly smaller than current construction. At14px/sigma0.65, compact marks become less conspicuous than the full bars. Mean added coverage falls61.6%; that is an exact ink reduction, not a predicted error increase. Human case omission and ownership errors could trade places. Do not adopt based on neat appearance alone.

**Dot — retain as unresolved candidate.** Clear all-uppercase runs preserve discrete marks with the largest horizontal gaps. Base identity survives in this qualitative inspection. Compared with short bar, the round dot carries less ink and costs more vertical extent. Existing terminal-dot geometry and apostrophe-like punctuation make exact feature ownership a concrete question. No collision was observed in the declared rows; broader punctuation/diacritic coverage is deferred.

**Attached overline — reject this implementation.** Generic bridges add branches to all capitals. The case mark becomes part of the base silhouette, visibly changing f/k/i/l/t and other simple forms. Leftmost-top anchor selection produces4-unit left overhangs on b/e/h/k/l/n/q/t/v/z. Natural repeated-marker horizontal clearance can fall to8.523units,0.199px at14px body. These are construction-specific failures; they do not prove every attached cue impossible. Fixing anchor rules glyph-by-glyph would add precisely the base-specific design burden this experiment seeks to avoid.

**Vertical scale1.15 — reject as sole current cue.** It supplies the smallest vertical footprint tested and no additional detached mark. However, mixed-case differences look weak across the inventory's existing height variation, especially when capital and lowercase forms are not the same adjacent identity. The all-uppercase line preserves its broad silhouette. This screen does not establish a robust sole capitalization cue. Larger scale would increase size costs; no threshold is guessed.

**Weight and other placements.** Generic weight was not rendered: no verified vector-offset implementation was introduced, and raster dilation must not masquerade as editable geometry. Weight-only case also requires separation from bold styling. Side marks consume useful horizontal space; under-marks move the ownership problem below the baseline and near punctuation. These remain proposals, not evaluated negative results.

## Latin controls and uncertainty

The comparison includes actual Roboto Condensed400, Noto Sans Regular and Source Serif4 default(wght400,opsz20) outlines at18px median26 body, native font advances. Conventional upper/lower forms provide redundant shape and size differences absent from scale-only R545. Their presence in the image does not establish a trained-performance ranking or require designing a second capital alphabet. Root inventory comparison should retain its broader optical-size controls.

[Arditi & Cho2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC2016788/) found conventional-case effects varied with size; physical letter-size differences complicate transfer. [Kinoshita et al.2021](https://cris.maastrichtuniversity.nl/en/publications/letter-identity-and-visual-similarity-in-the-processing-of-diacri/) found directional masked-priming asymmetry for added/omitted features, motivating separate missed-case and false-case outcomes. Neither source tests generic R545 markers. Feature ownership, case accuracy, fluent reading, comprehension and sustained comfort remain unmeasured here.

**Next justified case work:** compare full/short/dot case in exact mixed-length full-report tasks, preserving lowercase identity performance and separating missed versus misattributed marks. Until such evidence or a clear new geometric defect selects a winner, preserve existing case as provisional and avoid reshaping the36 bases for it.
