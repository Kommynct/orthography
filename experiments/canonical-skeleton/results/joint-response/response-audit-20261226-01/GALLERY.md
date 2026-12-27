# D6. Why do these comparisons fail?

[Protocol](../../../COLLISION_ATTRIBUTION.md) · [Row definitions](index.json) · [Overlay witnesses](matches.json) · [Support traces](support.json)

These panels use the archived D5 exports. Rows 00, 10, 01 and 11 show the start, added branch, deeper arc and both edits. All four groups were rejected. Slots 0–3 show the corner or junction, arc, straight segment and oval. Raw and minimized triplets are 14, 18 and 24 px.

![Filled regions](../response-audit-20261220-06/controls.png)

![Generating axes](../response-audit-20261220-06/generated-axes.png)

![Raw masks](../response-audit-20261220-06/raw-controls.png)

![Minimized masks](../response-audit-20261220-06/minimized-controls.png)

[All 33 offsets and six pair panels for every group](../response-audit-20261220-06/GALLERY.md)

## Same placements, different inputs

Each panel holds the highest visible match in D5 group 11 at the same two offsets. Left and right refer to slot order in the heading. A missing observation is replaced by its generating axis. Projection retains every horizontal coordinate and sample multiplicity of the straight slot and removes its vertical variation. Blue source is transformed onto orange target. Each row searches both directions. The last row uses the binding observer.

![Deep arc and segment](pair-1-2.png)

![Junction and segment](pair-0-2.png)

## Every distinct support loss

Black pixels are shared. Blue pixels disappear and orange pixels appear during minimization. These are the actual 64 px observation masks enlarged with nearest-neighbor sampling.

![All five support losses](support.png)
