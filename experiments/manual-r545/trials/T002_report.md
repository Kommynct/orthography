# T002: i foot reduction

**Recommendation: provisionally accept the base-outline change; defer adoption of the complete trial's natural uppercase layout while its unchanged legacy bar is unresolved.** Root owns acceptance and cumulative comparison. Active inventory was not modified by this trial.

## Exact intervention

Frozen R545 parent SVG SHA256: `2f7a2b34eedb9b84dfd60b557cbf8ec288e3c078bdc1beae245b4db9fad108d3`.

Trial SVG SHA256: `c95ebf5a7cb1dd5cff9b273ea9f6348e697494d20a4764143258da58a07163e7`.

Move i's vertical stem and right boundary left48 units; preserve left foot tip, stroke thicknesses, vertical dimensions and topology. Natural advance400 ->352; equal advance400 retained. Mapping and all other35 base paths unchanged. Capital-I bar attributes unchanged so this experiment exposes, rather than silently repairs, the case-layout interaction.

| Quantity | R545 | T002 |
|---|---:|---:|
| i ink width, units |348|300|
| i height, units |718.472|718.472|
| i vertical stroke, units |78.3|78.3|
| i foot thickness, units |83.519|83.519|
| i filled area, square units |78781.4319|74772.5199|
| i natural advance, units |400|352|
| Mean36 natural advance, units |392.9674682082|391.6341348749|
| Equal advance, units |400|400|
| Natural base side bearings, units |26/26|26/26|
| Repeated capital-I bar gap, units |66.652631579|18.652631579|
| Same bar gap at18px body, px |1.999578947|0.559578947|

Base width falls13.7931%; filled area falls5.08865%; equal-weight mean natural advance falls0.3393%. No vertical saving. Changes in English specimen width remain conditional on unchanged provisional labels and are not the optimization criterion.

## Visual findings

At clear18/24px the shortened foot remains a large horizontal branch attached to a tall upright. Equal-layout controls show the geometry change without advance saving; natural layout preserves26-unit bearings and shortens runs. The distinction from l's inward top return, z's second arm, t's top crossbar, 1's bulb, p's arch and7's angular bridge remains visible. No obvious new identity rival appeared in the all36 boards. At all four14px native phases the foot remains visible; no phase produced a visually straight-stem replacement. Repeated bases and inspected balanced mixed strings retained segmentation.

These are qualitative engineering observations, not human wrong-identity measurements. They support a modest width reduction while retaining macroscopic structure; they do not prove unchanged trained reading performance or an optimal final foot length.

**Observed unfavorable condition:** unchanged capital-I overline extends40.673684 units past the new base right edge and14.673684 past its352-unit advance. Consecutive capital bars have only18.652632 units between them. The corrected18/24px focus pages show a nearly continuous overhead line in natural all-capital repeats. Mixed-case bars also sit asymmetrically over the shortened body. No such bar-gap loss occurs in equal-advance controls.

The old fixed-width case construction should not force the base back to unnecessary width. Nevertheless, this complete trial SVG should not be promoted as a regression-free capitalized layout. Resolve capitalization through a separately specified generic rule, or retain explicit conservative capital spacing while that mechanism remains provisional. Any such change needs its own comparison; none was applied here.

## Evidence and review coverage

The archived `baseline/HUMAN_EVIDENCE.md` supplies the relevant limits: Wiley/Rapp's alphabet-relative distinctiveness and Bernard/Chung's feature-ownership evidence motivate whole-inventory and neighbor checks; neither supplies a transferable width optimum or R545 probabilities. Native rendering and exact measurements are category2 evidence. Qualitative inspection remains category4. No independently validated observer or trained-reader data used.

Rendered and visually inspected: both full alphabet charts with requested three-line specimens and Latin controls; all36 rival boards at18/24px in both layouts; all36 boards at14px across four native phases in both layouts; focus pages at18/24px,14px phase(0,0), and14px sigma.65; natural ordered-pair pages1–3; variable-length pages in both layouts. The other14px focused pages and equal-layout pair pages were generated for reproduction but are not counted as separately inspected evidence here.

The deterministic pair stream contains1296 distinct ordered pairs exactly once. Its rendered lines overlap by one symbol at wraps. The mixed stream contains each36 identity exactly five times before being divided into variable-length chunks. This establishes schedule coverage, not exhaustive human assessment.

## Reproduction and implementation repair

Run `python trials/T002_render.py` from the experiment directory. Source and protocol were written before the candidate comparison. Outputs are `T002_i_foot.svg`, `T002_measurements.json`, `T002_sequences.json`, full charts, rival grids, focus pages, pair pages and mixed-sequence pages.

Initial focus layout was invalid at24px: cells were too narrow, and opaque tile margins covered adjacent rows. Initial rival labels also overlapped tile margins. Both presentation defects were repaired by separate full-width focus pages and taller rival rows. Geometry and measurements did not change. Invalid images remain explicitly suffixed `_invalid_layout`; `T002_render_correction.json` records the defect. Findings above use corrected figures only.
