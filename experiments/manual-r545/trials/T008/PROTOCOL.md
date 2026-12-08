# T008: join the 8 shaft to its cup

Parent R550, `accepted/R550.svg`, SHA-256 c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831. Written before candidate editing or comparative results, 2026-12-08. Neutral label 8; mapping fixed.

## Observed weakness and hypothesis

Initial baseline inspection sought a counter-opening repair. Actual magnification instead exposed a small white break at the foot of the central shaft. The cup contour has positive signed area (+62708.683661), while bulb and shaft have negative signed areas. Under the declared nonzero fill rule their overlap cancels. This is present in authoritative R545 and R550; it is not an SVG-conversion mistake. Do not silently repair the baseline or presume the original intention.

Test the coherent alternative of a connected three-pronged structure: reverse only the cup contour direction, retaining every curve and endpoint. Cup, shaft and bulb then contribute ink with the same winding. This fills the small shaft/cup overlap instead of canceling it. Hypothesis: a consistent integrated junction removes a fragile subpixel break without changing the broad silhouette, the two lateral channels, body size, spacing or case policy. No universal connectedness advantage is assumed. This trial supersedes the initial channel-width idea before any candidate was made.

## Exact intervention and invariants

Reverse the first closed contour of 8. Preserve its geometric locus exactly. Bulb and shaft commands remain byte-identical. All35 other base paths, all26 case definitions, mapping, bounds, baselines, equal400/natural400 advances, natural origin and pitch remain fixed. No path expansion, thinning, stroke count score, additional spacing, recentering or rescaling.

## Conditions and risks declared before results

Primary: native18/24px per frozen600-unit body; clear14px at phases(0,0),(.375,.25),(.5,.5),(.75,.75). Equal400 and natural layouts. Compare parent R550 and frozenR545. Inspect 8 against every base, repeated8, h/q/s/o/1/3/g and variable-length balanced runs, mixed case and required specimens. Existing strong Latin examples accompany full-alphabet output. Inspect actual rendered images; raw image distances and threshold topology remain diagnostics only.

Main risks: filled junction makes lower cup too heavy, sacrifices a useful open-space cue, increases resemblance to h/q/s, or worsens repeat grouping. Topology change may be too small to affect ordinary recognition. Compare apparent segmentation at comfortable size before consulting stress conditions. Secondary14px sigma.65 and10px stress never decide alone. Inspect reverse polarity by coverage inversion without claiming an ocular model.

Accept provisionally only if the integrated junction is visually more coherent at ordinary sizes, there is no material observed new rival/grouping regression, and added ink remains strictly localized. Defer if benefit exists only at extreme size/threshold. Reject if lower mass or loss of useful separation outweighs benefit. No reading speed, error probability, human comfort or global superiority claim.

## Evidence and transfer limits

W3C SVG2 painting section13.4.2 defines nonzero winding, directly explaining cancellation. https://www.w3.org/TR/SVG2/painting.html#FillRuleProperty (checked2026-12-08).

Coates, Bernard & Chung2019, https://pmc.ncbi.nlm.nih.gov/articles/PMC7781227/, motivates full-string inspection for feature migration/masking/doubling. Its peripheral Latin trigram results do not prove that this junction should be connected or predict R545 errors. Existing protocol/EVIDENCE.md supplies contrast, weight and inventory-relative distinctiveness cautions.

Baseline investigation image intentionally contains an oversized80px row that clips at the right page edge; use only its first isolated8 and intact smaller rows. The trial evidence must use fitted strings with fixed scale and no edge clipping. No acceptance inference comes from the clipped baseline row.
