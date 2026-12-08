# T003: g counter width result

Trial complete; root acceptance decision pending. Baseline parent R545, not a cumulative accepted predecessor. Exact trial SVG: ../T003_g_counter.svg; SHA256 0a456c291147a54a42913b2b41532f5d187cdec4c770cb9776064b53d8ae74b4. Protocol ../T003_PROTOCOL.md was written before comparative rendering. No active geometry changed.

## Exact edit and costs

Only g path changed, plus its explicit natural advance. Every original Bezier control point x moves by36*smoothstep((x-150)/100), clamped outside150–250. Left controls remain fixed; right controls translate36. This edits control points directly and preserves segment type; it is not pointwise nonlinear warping of the original curve. Mapping, all35 other base paths, original capital bars and y coordinates stay unchanged.

| Quantity | R545 | T003 | Change |
|---|---:|---:|---:|
| Ink width |348|384|+10.34%|
| Natural advance |400|436|+9.00%|
| Mean natural advance over all36 equally |392.967468|393.967468|+0.2545%|
| g counter area |38038.384058|44733.259024|+17.60%|
| g filled area |85662.957948|92801.288191|+8.33%|
| g body height |707.5877|707.5877|Unchanged|
| Equal400 right bearing |26|−10|10-unit overhang|
| Equal400 consecutive g clearance |52|16|−69.23%|
| Natural consecutive g clearance |52|52|Unchanged|

At18px frozen body reference, extra natural advance is1.08px per g. Equal layout preserves advance while reducing clearance; this condition visibly packs repeated shapes more closely. Natural layout exposes the width cost and retains side clearance. This is horizontal enlargement of part of the shape, not a free efficiency gain.

Exact polynomial area integration and horizontal curve intersections appear in measurements.json. At sampled y60/90/120/180/240/300/360/420/450, no horizontal wall intersection width decreases. This does not prove that all normal-to-curve stroke widths are preserved. Lower right wall thickens substantially: y60 right wall73.20→96.96, y12053.77→70.12. Main central aperture gains: y180141.22→170.71, y240164.75→197.13. Upper pointed aperture barely changes: y4209.276→9.470. Trial mainly enlarges the lower cavity rather than repairing its entire taper.

## Actual visual review

Inspected comparison.png, primary_phases.png, all four rivals_{equal,natural}_{18,24}.png sheets, variable_sequences.png and complete_alphabet.png. Primary phase sheet shows four declared phases at18/24px in both layouts. Whole36 sheets use phase(.375,.25). Four14px phases and a .65px blur condition remain in comparison.png. Complete chart preserves requested three-line specimen, current generic overlines and strong Latin controls.

The natural-layout lower opening is modestly clearer at18/24px while the tall hooked silhouette remains intact. The difference is more obvious under14px mild blur. No new obvious rival appeared in the inspected all36 strings; b/k/w/x/3/5/8 remained structurally different. This is bounded qualitative review, not measured human confusion or exhaustive contextual assurance.

Equal400 repeats look more congested. This is expected from16-unit extreme clearance and is retained as an unfavorable control. Natural advance436 avoids that particular cost but consumes width. Existing capital bar stays unchanged, so its center is18 units left of the new ink-box midpoint; overline-body alignment is not optimized here. No newly overlapping case marker was seen in inspected GgGg runs.

## Raster diagnostics, including adverse conditions

At14px and Gaussian sigma.65, a .5 coverage threshold gives zero enclosed holes for baseline in all four phases, and one for T003 in all four. At.25 both retain a hole; at.75 both lose it. At14px clear, .5-threshold holes remain present in every trial phase. At18px clear phase(.375,.25), however, .75-threshold hole count changes2→0. Every threshold/phase remains in measurements.json; no selection of a favorable threshold supplies acceptance.

These are grayscale/topological diagnostics. They do not establish perceived closure, error probability or reading speed. Native visible structure matters more than a single binarization. The upper taper remains vulnerable; extra width did not uniformly repair every thin region.

## Interpretation

T003 is a defensible natural-width candidate: visible moderate cavity enlargement, no observed new strong rival, balanced advance cost about0.255%. It is not an unconditional improvement in every measured layout. Clear-size benefit is modest and its strongest numerical change is a secondary blur condition. Root should judge whether ordinary-size aperture gain justifies width and ink costs, then test any accepted combination against its immediate predecessor and R545. Do not accept solely for the threshold-hole result, and do not claim human-reading superiority.

Evidence: Kwon & Legge2013, https://pmc.ncbi.nlm.nih.gov/articles/PMC3586998/ (resolution/contrast interaction); Coates, Bernard & Chung2019, https://pmc.ncbi.nlm.nih.gov/articles/PMC7781227/ (neighbor feature ownership); Oderkerk & Beier2022, https://pubmed.ncbi.nlm.nih.gov/34704915/ (width and peripheral target recognition). Each supports a mechanism under its own studied conditions; none tests R545.

Reproduce: python trials/T003/build_and_review.py. Required dependency APIs were inspected in installed fontTools4.61.1; existing project renderer and installed numerical/image packages reused. No font construction, assignment change, new dataset or independent reserve access.
