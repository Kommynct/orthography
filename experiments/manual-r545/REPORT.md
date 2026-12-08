# R550 manual refinement result

2026-12-08. Current accepted SVG SHA256: `c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831`.

Four base forms changed: s, i, g and t. A separate generic capitalization revision makes overlines follow each base's natural ink width. All36 provisional assignments remain unchanged. Thirty-two base paths remain exactly R545. These are provisional engineering improvements; trained reading speed, accuracy, comprehension, comfort and sustained-reading superiority remain unmeasured.

## Current inventory and exact changes

![Complete R550 inventory, uppercase examples, required specimens and strong controls](figures/current_alphabet.png)

| Revision | Intervention | Measured benefit | Cost or remaining uncertainty |
|---|---|---|---|
| R546, T001 | Reinforce s outer waist boundaries by14 units with smooth taper; inner boundaries, crossbar, endpoints and extent retained | Representative waist35.098→49.098units; clear14px phase-dependent threshold components1/5/3/1→1/1/1/1 | Ink coverage about+12%; stress10px sigma.65 component count1→3 from newly visible threshold islands; no human recognition estimate |
| R547, C001 | Generic width-following overline; original height100 and vertical position retained | Narrow U/X/Z repeated-marker gaps38/53/25→66.65units; supports subsequent narrower i/t | Smaller marker area; no demonstrated case-error benefit or vertical saving |
| R548, T002 | Shorten i foot by48units, retain upright and foot thicknesses | Ink width348→300; natural advance400→352 | Shorter directional arm and smaller I marker; no measured orientation-error rate |
| R549, T003 | Expand g lower counter by moving rightward control coordinates, maximum+36units | Enclosed area38038→44733square units,+17.6%; lower opening about0.9–1.0px wider at18px body | Width348→384; natural advance400→436; upper taper improves little; right wall thickens; repeated equal400 control becomes crowded |
| R550, T004 | Shorten t bar24units on each side; upright unchanged | Ink width348→300; natural advance400→352; each arm still119.295units beyond upright | Lower raw t/1 image distance in some conditions; smaller T marker; no measured human noninferiority |

Each accepted change has its own record and commit. [Development index](records/INDEX.md) routes to exact path edits, protocols, parent/trial SVGs, results and unfavorable alternatives. `active/inventory.svg` is the sole editable source; `accepted/` contains immutable snapshots. No derived candidate JSON is maintained.

![Frozen R545 above R550, equal400 and natural layouts](figures/accepted_changes.png)

The g expansion deliberately pays for counter opening with width. Its extreme ink gap in repeated equal400 cells falls52→16units. A separately declared equal440 comparison gives both inventories the wider cell, with gaps92→56; natural layouts retain52. See [width controls](trials/T003_cumulative_results/width_controls.png). This is not evidence for a same-width counter improvement. Equal400 remains a regression fixture, not a geometric requirement.

## Assignment-independent efficiency

All36 identities receive equal weight. Natural advance is true ink width plus52units, with explicit26-unit bearings. No kerning, English-frequency weighting or per-glyph scaling. Fixed reference600units and baseline persist across revisions.

| Metric | R545 | R550 | Change |
|---|---:|---:|---:|
| Mean36 ink width, units |340.967468|339.300802|−0.4888%|
| Mean36 natural advance, units |392.967468|391.300802|**−0.4241%**|
| Mean36 natural advance at14px body |9.169241|9.130352|−0.038889px|
| Equal-control advance, units |400|400|Unchanged|
| Full62 vertical envelope, units |929.7544|929.7544|Unchanged|
| Nominal pitch, units |1120|1120|Unchanged|

R550 natural mean is2.1748% below the old400-unit cell. That larger percentage combines the geometric edits with a change from fixed to natural spacing; only0.4241% compares revised geometry under the same natural-spacing rule. No final bearing, word-space or line-pitch recommendation follows.

## Strong typography comparisons

[Full comparison report](evidence/comparators/REPORT.md) retains Nimbus Sans Narrow, Roboto Condensed, Liberation Sans/Serif, Source Serif4 at opsz8/12/20, DejaVu Sans Mono and verified Elian Bitmap Serif. All use actual outlines with native antialiasing. Both median lowercase26 and median base36 body normalizations remain visible. Equal body height is not equal usable reading size or equal performance.

Compact reviewed panels retain R550/R545 natural, Nimbus, Roboto, Liberation Sans and Source Serif4 opsz20 under [median26](figures/strong_controls_median26.png) and [median36](figures/strong_controls_median36.png). Their48 rendered rows have separate boundary/coverage receipts in figures/summary_receipts.json. The complete roster and all52 measured conditions remain in the comparison data; the compact panels are presentation subsets, not a replacement benchmark.

At14px reference body, R550 natural width differences are:

| Control | Balanced36, median26 / median36 | Provisional English paragraph, median26 / median36 |
|---|---:|---:|
| Nimbus Sans Narrow |−3.79% / **+10.38%**|**+11.04% / +27.39%**|
| Roboto Condensed |−13.11% / **+3.13%**|**+0.66% / +19.48%**|
| Liberation Sans |−22.84% / −10.40%|−11.17% / +3.15%|
| Liberation Serif |−26.99% / −8.24%|−13.50% / +8.70%|
| Source Serif4 opsz20 |−27.71% / −14.47%|−17.23% / −2.08%|
| DejaVu Sans Mono |−30.87% / −19.55%|−30.45% / −19.06%|
| Elian Bitmap Serif |−54.85% / −24.75%|−49.71% / −16.19%|

Negative means narrower. The reversal against condensed Latin between normalizations is a material limitation, not grounds to choose the favorable denominator. Source Serif optical sizes8/12 also remain in the full report. Dotsies remains an archived letter-only compactness reference; no absent binary or invented digits were reconstructed.

The unchanged307-character development paragraph measures2857.32→2820.08px under natural layout at14px body; both wrap into7lines at500px. This1.303% reduction depends on the provisional mapping and spaces and was not an optimization objective. Nimbus uses6/5lines under median26/36; Roboto7/6. Candidate pitch remains26.133px at14px body. At18px median36, candidate full62 envelope27.893px exceeds Nimbus24.434px and Roboto24.317px. Vertical footprint remains unresolved.

## Capitalization decisions

[Case comparison](case/case_comparison.png) holds R545 bases fixed and includes conventional Latin sequences. Mixed case, repeated capitals, identifiers and existing punctuation fixtures were rendered.

| Mechanism | Disposition |
|---|---|
| Width-following full overline | Provisionally accepted. Preserves original robust thickness and base identity; narrows only to track natural widths. Case ownership remains a perceptual prediction. |
| Common-height full overline | Not promoted. No vertical-envelope saving; mark becomes more detached from shorter bases. |
| Short160×80 overline | Deferred. More separation but about61.6% less marker coverage, only0.596px envelope saving at18px body. Detection tradeoff unresolved. |
| Detached dot | Deferred. Smaller signal and punctuation/terminal ownership risks; tested placement is taller than baseline. |
| Attached full overline | Tested construction rejected. Bridge changes base silhouette; some overhangs and repeated-marker gaps worsen. Other possible attachment rules are not ruled out. |
| Vertical scaling1.15 alone | Tested mechanism rejected as sole cue. Case relies on size differences amid already varying natural heights. |
| C002: thickness100→80 alone | Deferred after direct SVG trial. Full62 upper ink extent falls20units(0.6px at18), but marker area falls20% and advances, pitch, wrapping and required three-line block do not improve. Clear marks remain present; no convincing ownership gain observed. |
| Generic weight, side/under marks | Reasoned candidates only, no acceptance. Raster dilation was not substituted for actual vector construction. |

Accepted formula is `x=xMin+7.32631578947368`, `width=inkWidth−14.65263157894736`, with prior y and thickness. All capitals reference their base path. This preserves66.652632-unit repeated-marker gaps under the current natural bearing rule. Legacy full-width bars on shortened i/t visibly encourage a continuous overhead rail; those unsuccessful trial constructions remain indexed. No base was widened to accommodate them.

[C002 decision and evidence](records/C002.md) isolates thickness from the earlier short-bar trial. It additionally checks synthetic generic marks on the ten digit-labeled neutral forms, without changing their encodings or actual case semantics. Both100/80 marks remain visible in the reviewed fixtures. Some thinner-mark native14 peaks fall below full black; these are sampling costs, not human error probabilities. R550's100-unit construction remains accepted; no optimum thickness is claimed.

## Evidence and residual inventory risks

[All36 inventory review](records/INVENTORY_REVIEW.md) records each form's structural cue and likely liabilities. All requested target relationships received investigation. m/0 and0/5 keep distinct eye/diamond/triangle structures; h/q keeps prong-count and lower-loop/step differences; h/o still shares a rotated trident motif but h has an additional substantial loop. n/7 andw/x retain orientation-related risks. i/l andz/i remain part-whole relations, with retained return/second-arm cues after i shortening. l/0,4/5,p/q andm/e remain explicit regression fixtures.

3,5 and8 retain visible ordinary-size counters; arbitrary threshold losses under strong blur did not justify replacing their structures. The g edit improves only part of its cavity. Repeated structures and case roofs can still group perceptually even when projected ink does not overlap. Neither bounding-box clearance nor raw optical distance proves successful segmentation.

Published evidence informed targeted engineering rather than a synthetic recognition score. [Bernard et al.2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3642228/) motivates local stroke checks without assuming more ink means faster reading. [Coates, Bernard & Chung2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC7781227/) motivates whole-string review because neighboring features can migrate, mask and duplicate. [Arditi & Cho2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC2016788/) makes physical-size confounds relevant to case comparisons. None validates these R550 edits or supplies trained-reader effect sizes. Broader research and transfer limits remain in [evidence notes](protocol/EVIDENCE.md).

## Verification and stopping point

Authoritative R545 JSON retains SHA256 `8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943`. SVG conversion matched paths, case rectangles, mappings, bounds and1,340 native raster comparisons exactly before editing. All accepted changes were compared with their immediate parent and frozen R545. Primary review emphasized clear18/24px, with four14px raster phases and secondary14/10px stress. Balanced pairs, repeated symbols, controlled neighbors and variable-length strings supplement isolated all36 rival views. Generated triplet schedules are not represented as fully visually inspected.

[Final independent engineering audit](records/FINAL_AUDIT.md) checks cumulative identity, case structure and geometry. It is an independent agent review, not human experimental data. The final comparator run covers52metric conditions and260 rendered rows, with zero boundary ink in those frames. Unvalidated optical values remain diagnostics. Presentation-layout and upload defects encountered during development are disclosed in the relevant record and repaired; original adverse geometry conditions remain preserved.

This batch stops at R550 because the next obvious broad changes—removing shared directional motifs, reducing global height or substituting a much smaller case cue—lack a comparably specific, favorable engineering case in the inspected evidence. That does not establish optimality or prevent later manual work. Remaining uncertainty concerns whole-inventory learning asymptotes, directional error distributions, ownership under crowding, case recognition, reader variation including dyslexia, and sustained comfort. No direct human outcome has been sacrificed knowingly; noninferiority has not been experimentally established.

R550 is a stronger, modestly more efficient engineering candidate than frozen R545 on the identified local issues. Superiority over strong Latin typography remains unproved, and the current evidence does not justify declaring the inventory mature. Character assignment, final proportional typography and a monospace variant remain deferred.
