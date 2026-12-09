# T010: widen neutral h's lower enclosure

**Provisionally accepted as R555.** Parent R554 and frozen R545 remain immutable. Publication receipt is tracked separately in [COMMITS.json](../../records/COMMITS.json); this decision does not claim trained-human improvement.

## Hypothesis and exact modification

The lower closed enclosure supplies a structural cue beyond the upper prong motif shared with other forms. Its counter was already open at ordinary sizes. [PROTOCOL.md](PROTOCOL.md), written before editing or comparative results, proposed widening that existing cue without enlarging the glyph or giving it more space.

Move lower outer walls x86→73 and314→327, and inner walls151→138 and249→262. Move corresponding quadratic controls at y180/185 by the same13 units. Preserve transition endpoints, inner roof, upper prongs, bottom, baseline and all other coordinates. These coupled inner/outer changes preserve65-unit straight sidewalls and bottom. Curved transitions change; constant perpendicular thickness is not claimed.

Only h's base path changes. H references that base; its marker stays exact. All36 bounds, mapping, equal/natural advances, origins, reference scale, line pitch and remaining35 paths match R554. [geometry.json](geometry.json) records exact source fragments and measurements.

| Measurement | R554 | R555 | Consequence |
|---|---:|---:|---|
| Straight counter width | 98 | 124 | +26.530612%; +0.78px at18/600 |
| Counter area | 18528.333333 | 22805.333333 | +23.083566% |
| Filled base area | 110806.666667 | 112622.333333 | +1.638590%; heavier lower mass |
| Lower outer width | 228 | 254 | Less local side space |
| Repeated lower-enclosure gap | 172 | 146 | Stronger lower-band rhythm |
| Full width / height | 348 / 580 | 348 / 580 | No extra physical size |
| Straight sidewall / bottom | 65 / 65 | 65 / 65 | Unchanged |
| Mean36 natural advance | 389.634135 | 389.634135 | No horizontal saving |
| Full62 vertical envelope | 929.7544 | 929.7544 | No vertical saving |

The minimum sampled horizontal curved-wall section changes64.617237→64.608635 units; maximum67.337415→70.305120. These values sample1001 horizontal sections over y119…220, not normal thickness or a proof of minimum contour separation. Full bounds remain[26,−38,374,542]. Upper prongs still set52-unit repeated whole-outline clearance.

## Actual rendered review and decision

Root reviewed native sampling with all four14px phases, primary18/24 focus contexts, all36 rivals at natural18 and equal24, variable-length natural strings, focused14px pages at phases0 and(.75,.75), strong Latin controls and the promoted complete alphabet. [ROOT_REVIEW.json](ROOT_REVIEW.json) gives the exact opened-file hashes. The separate reviewer inspected26 images including both layouts at18/24, all four14px phases, all36 contexts, mixed case, repeated forms, controls and secondary blur; see [INDEPENDENT_REVIEW.md](INDEPENDENT_REVIEW.md) and [INDEPENDENT_AUDIT.json](INDEPENDENT_AUDIT.json).

At18/24px the lower part is more explicitly a closed box beneath the three prongs. That strengthens an existing non-orientation cue in h/o and h/q sequences. It does not remove the dominant prong rhythm or establish a human confusion reduction. The counter was already visible in the parent; no collapse repair is claimed.

The candidate retains the upper structure and differentiated lower placement against m,6,8,3,q,o and the rest of the inventory. No material new rival, boundary fusion or case-marker failure was observed in inspected upright scenes. Wider lower mass produces a stronger row of boxes in repeated h/H. This negative-space and texture cost remains real despite unchanged full bounds. No additional widening is endorsed.

Native14px phases retain the lower opening and connected transitions, with expected edge-weight variation. Severe blur and stress samples remain supplementary. Strong Latin controls retain substantial advantages in conventional case and ordinary proportional texture; this single unchanged-width modification supplies no new compactness advantage over them.

The decision is a bounded engineering judgment: more explicit existing structural cue at identical full geometry dimensions and spacing, without a material observed ordinary-size regression. Human peripheral recognition, directional confusion, speed, accuracy, comprehension, comfort and sustained reading remain unmeasured. The h/o orientation-family concern is still open; no new rotated/reflected candidate experiment was performed in this trial.

## Adverse diagnostics and integrity

Raw clear18 equal-layout coverage differences decrease for h/o99.000000→92.325500, h/q92.117645→89.874512, h/3 77.027451→73.741180 and h/8 78.278427→77.031372px². Other differences increase, including h/m88.031372→93.019608 and h/6 83.290199→84.686272. Full30,240-row results remain in evaluation/all_pairs.csv.gz. These are unvalidated image diagnostics, not recognition probabilities or promotion thresholds. Structural counter evidence and raw overlap need not agree.

Native total coverage rises approximately1.477–1.675% across clear conditions. Thresholded foreground-component counts match parent, including pre-existing secondary blur fragmentation. Such counts do not measure counter recognition. The1770 context receipts report zero boundary ink; generation coverage is separate from actual visual-review coverage.

Compared with frozen R545, cumulative mean natural advance remains0.848247% smaller and mean ink width0.977610% smaller. T010 adds neither saving. Every identity retains equal importance; no provisional English frequency was used.

Candidate SHA256: `478eb61bc960bd460f1d14259f2d21df7508829892fa3697383f0a60e96c6302`.

Accepted R555 SHA256: `c5987fc74cbefd313c1115fbda6474118a5da4d86327dcfd000225e590d147d8`.

[PROMOTION.json](PROMOTION.json) records248 exact native matches between candidate and promoted SVG across all62 identities, equal/natural layouts and18/24px phase(.375,.25). Revision/title metadata changes do not alter rendering.

## Evidence and reproduction

Reuse [EVIDENCE.md](../../protocol/EVIDENCE.md): Wiley/Rapp on inventory-relative distinctiveness, Coates/Bernard/Chung on feature ownership in neighboring strings, Kwon/Legge on contrast-resolution interaction and Bernard et al. on weight tradeoffs. None validates this13-unit displacement or predicts an R545 reading effect.

From the experiment directory: `python trials/T010/build.py`, `python tools/evaluate.py accepted/R554.svg trials/T010/T010_h_enclosure.svg --changed h --output trials/T010/evaluation`, then `python trials/T010/render.py`. Preserve original outputs before replaying; named output directories are overwritten. Existing comparator measurements transfer only where exact bounds/advances invariance supports them, not as unchanged pixel evidence.
