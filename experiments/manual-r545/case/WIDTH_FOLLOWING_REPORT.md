# Width-following full case bar

**Decision:** preserve as a promising case-construction candidate; no active SVG or accepted case mechanism was changed. The extension repairs a specific natural-spacing mismatch with a substantially smaller signal reduction than the short160×80bar. No trained case-recognition or ownership improvement is claimed.

`WIDTH_FOLLOWING_PROTOCOL.md` was written before renders. `render_case.py` now supports the manual root and selected editable SVG directly. Both original inputs stayed unchanged:

- R545 SVG SHA256`2f7a2b34eedb9b84dfd60b557cbf8ec288e3c078bdc1beae245b4db9fad108d3`.
- T002 narrower-i SVG SHA256`c95ebf5a7cb1dd5cff9b273ea9f6348e697494d20a4764143258da58a07163e7`.

These are separate case comparisons on separate fixed base inventories. They are not combined into one performance sample. R545 retains every original shape; T002 contributes its separately proposed300-unit-wide i body.

## Exact mechanism

For each upper/lower pair, retain original bar y and height100. Set bar x to base true xMin+7.32631578947368 and bar width to base true width−14.65263157894736. The original bar remains exact for original x26…374bodies. Shape j differs by0.00092units of bar width because its true extent is347.99908; J native pixels remain identical in all12 checked size/phase conditions.

No base path, baseline, advance, natural origin, space, marker thickness or marker height changes. Under the declared natural rule advance=body width+52, same-identity repeated-bar horizontal gap becomes66.65263157894736units. This geometry is independent of provisional character frequency.

## Measurements

Native added-mark coverage is uppercase minus lowercase grayscale coverage,18px reference body, phase(.375,.25). It is not a visibility score. Equal400 and natural advances remain identical between each mechanism pair.

| Base label | Original bar width | Following bar width | Original natural repeat gap | Following gap | Added-mark coverage decrease |
|---|---:|---:|---:|---:|---:|
| u |333.347368|304.511168|37.816432|66.652632|8.69%|
| x |333.347368|319.973934|53.279197|66.652632|3.99%|
| z |333.347368|291.740848|25.046112|66.652632|12.48%|
| i in T002 only |333.347368|285.347368|18.652632|66.652632|14.40%|

R545 mean added-mark coverage across26identities falls0.968%; T002 falls1.522%. The initial short160×80bar reduced it61.6%. These magnitudes compare construction costs, not expected recognition losses.

T002's frozen-width I bar extended14.673684units beyond its natural cell's right edge. Following the base width removes that overhang. T002 uppercase I ink width falls340.673684→300units; advance remains352. Required specimen advances and all base geometry remain unchanged. Both mechanisms retain whole-inventory vertical extent−41.7544…888units. This is a segmentation/ownership-oriented construction change, with no additional horizontal advance or vertical savings.

## Rendered findings

Inspected baseline/T002 `width_following_repeats.png` and `width_following_phases.png`, plus complete T002 width-following inventory/specimen page. Repeated capitals cover every letter. Mixed-case identifiers, punctuation and exact required specimen are present; equal400 and natural layouts stay alongside one another. Primary rows use24/18px;14px includes four phases and a supplementary sigma0.65row.

At ordinary clear sizes, changed bars remain broad and conspicuous. Repeated narrow I gains visibly clearer breaks between its bars under natural layout. U/X/Z gain more consistent separation from neighboring capital marks. Bar thickness and body/mark vertical gap remain intact. No material new base-identity or punctuation collision was observed in these rows. The narrower bars still cover most of each base's width, unlike the much shorter earlier candidate.

There is a measurable countervailing signal reduction on each affected capital. Smaller total mark ink can make case presence less robust in some conditions even if mark ownership improves. Inspection cannot quantify that tradeoff. The test also does not establish that66.652632units is optimal; it restores the original equal400 inset relationship. Much narrower future bodies could require a minimum mark width or another mechanism, which must not silently expand their advances or constrain their base design.

**Recommendation to root:** this is a defensible provisional construction refinement if the project continues with full overlines during natural-width exploration. Keep its case decision separate from T002 base acceptance. Adoption would need an explicit case revision record and actual SVG rectangle changes; this agent made neither. Preserve original full-bar results for comparison and retain short-bar/dot alternatives as separate unresolved mechanisms.

## Portability and integration

Copy this case_exploration directory into the manual experiment. `render_case.py --root ROOT --svg SVG --modes frozen_overline width_following --output OUTPUT` reads ROOT/tools, ROOT/inputs/fonts and the selected SVG. It also auto-discovers a parent manual root when copied inside it. Legacy `--bundle` remains supported for the original six-mechanism reproduction.

Noto Sans punctuation is bundled at`inputs/fonts/NotoSans-Regular.ttf`, exact SHA256`89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d`, with its archived copyright notice. Existing root Noto Sans takes precedence only when its hash matches. Other comparator inputs come from root. No full attachment or network access is required in root/SVG mode. Runtime includes existing svgpathtools1.8.0 for the sampled highest-point attached-bar experiment; it is unused by the width-following mechanism itself.

Per-input `results.json` and `invariant_check.json` record exact source hashes, declared advances/origins, base identity preservation, marker bounds and native phase rows. No root file was edited by this extension.
