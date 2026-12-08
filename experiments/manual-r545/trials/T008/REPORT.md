# T008 result: joined shaft/cup in neutral 8

Provisionally accepted as R552 after isolated R550 and cumulative R551 review. Authoritative editable SVG now contains the joined construction. Frozen R545/R550 remain unmodified. This is an engineering geometry choice, not a claim that the earlier author intended a different winding.

## Exact change and measured result

Reverse only the first closed contour (cup) of8. Every original curve locus and endpoint remains fixed; bulb and shaft subpaths are byte-identical. Cup now shares negative winding with shaft/bulb. Under nonzero fill, their former cancellation region becomes filled. Added geometric ink is3003.287904521square units, exactly the shaft/cup intersection x167.5..232.5, y0..54.9914530892. Width348, height718.4737, natural/equal advance400, origin0, mapping, case definitions, full inventory dimensions and pitch are unchanged.

`representation_control.py` explains why outline locus equality is insufficient for native equality. Original/reversed isolated cups have the same geometric locus but differ by one8-bit coverage level along some unchanged edges. For24/18/14px × four phases, full8's exterior delta equals that isolated-cup delta exactly outside the analytical junction bbox plus1px partial-pixel margin. Maximum exterior change+1/255, residual0 in all12 conditions. Therefore geometric addition is localized; native raster differences are explicitly not confined exactly to it. An independent reviewer reproduced the same attribution with2px margin. No recentering, normalization or contrast adjustment.

Native coverage gain at18px across four phases is2.960784,4.262745,4.223530,3.976471px²; no coverage is removed in any20 recorded clear/blur/stress conditions. Greater ink is not itself a reading benefit. At18px phase(.5,.5), binary.5 foreground count changes2→1; at14px.5 threshold it is1→1 at all phases. Several blur14/.75 and stress10/.75 threshold counts worsen from1→2 because new threshold islands appear; no human fragmentation or recognition probability follows. Full favorable/unfavorable values remain in localized_measurements.json.

## Actual visual decision

At18/24px the lower shaft now meets its bowl coherently, removing a fragile white interruption. The bottom is visibly heavier. The two long lateral channels, two outer terminals and upper bulb remain clear. No material new8/h,8/q,8/s,8/1 or other base collision was observed in full36 equal24/14, natural18, primary12phase, repeated/alternating and mixed-case contexts. h retains lower enclosure; q cup/stem arrangement; s crossbar/four curling terminals;1 lower bulb. Synthetic uppercase layout needs no adjustment because all body extents and upper geometry are identical.

Root opened sampling, all36 equal24/14, natural18, primary24/18/14fourphase and context sheets, plus cumulative R551/R552 contexts and complete alphabet. Independent reviewer opened primaryphases, sampling and natural18all36, checked protocol/path and isolated-cup attribution. Balanced pair pages receive additional cumulative review before final batch delivery; generated schedules are not human full-report tests.

The preregistered localization requirement is fulfilled for the filled geometric set. Native exterior coverage changes are disclosed and attributed, not hidden or treated as geometric expansion. Case definitions, width and all layout metrics remain unchanged, so this revision offers no horizontal/vertical saving. Predicted benefit is a more stable integrated junction; trained recognition, peripheral ownership and sustained comfort remain unmeasured.

## Reproduction and evidence

Run build.py, review.py and representation_control.py from this folder through Python; existing tools/evaluate.py supplies full36 raw diagnostics and schedules. Parent accepted/R550.svg, isolated T008_joined8.svg, cumulative accepted/R552.svg. Immediate cumulative parent accepted/R551.svg; protocol/T008_CUMULATIVE.md retains pre-integration conditions. Native Agg and explicit nonzero filledSVG, no font packaging.

Primary source for fill semantics: https://www.w3.org/TR/SVG2/painting.html#FillRuleProperty . Human feature-ownership motivation and transfer limits remain in PROTOCOL.md and protocol/EVIDENCE.md. No human performance claim derives from winding or image diagnostics.
