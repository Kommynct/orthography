# T003: g counter width trial

Frozen before comparative rendering, 2026-12-08. Parent: immutable baseline/R545.svg. No changes to active inventory or assignments. Isolated trial; any later integration must be reviewed against its actual accepted predecessor.

## Weakness and hypothesis

R545 g has a narrow pointed interior whose native grayscale appearance changes under sampling and mild blur. Its tall hooked silhouette is already useful. Hypothesis: allow the right portion modest additional horizontal room while keeping the left stem fixed; counter can gain visible area without thinning the right wall through a counter-only cut.

Edit one filled SVG path. Move each g control point x to x+36*smoothstep((x-150)/100), with smoothstep clamped to0 below150 and1 above250. This is a direct control-point edit, not a nonlinear raster warp: each original Bezier segment remains a Bezier segment with its adjusted control points. Left controls at or below150 stay fixed; right controls at or above250 translate36 units. Transitional curves change and their wall thickness must be measured, not presumed preserved.

Expected true width348→384 units. Natural advance400→436, side bearings26 retained. Equal400 advance remains a declared control and may produce right overhang10 units; neighboring gap expected to shrink52→16 units for a following xMin26 form. Neither condition may be silently rescaled or individually recentered. This additional physical width is the treatment, not a costless geometry improvement.

## Evidence and risks

Kwon & Legge2013 supports concern about resolution/contrast interaction, not an R545 counter threshold. Coates, Bernard & Chung2019 motivates whole-neighbor inspection. Width-dependent peripheral target evidence supports exploring relaxed proportions but supplies no reading prediction.

Potential regressions: increased width; altered hooked silhouette; thinner transitional walls; reduced equal-layout clearance; increased similarity to b/k/w/x/3/5/8, including every other inventory member; changed overline/body alignment. Existing capital rectangle stays unchanged to isolate base geometry. Case ownership cost is reported, not repaired in this trial.

## Conditions and decision

Use fixed600-unit body reference, common original baseline, no fitting or contrast normalization. Primary clear18/24px, four native phases(0,0),(.375,.25),(.5,.5),(.75,.75);14px sampling check;10px and sigma.65 at14px secondary stress. Equal400 and natural layouts both retained. Inspect native-sized comparisons, enlarged pixel detail, target+all36 pair strips, repeated g, mixed variable-length strings and the exact required specimen. Strong Latin comparisons use existing chart controls.

Measure exact bounds and layout costs; estimate filled/counter areas from Bezier contours with declared numerical precision; inspect horizontal cross-sections to expose wall changes; preserve per-condition topology thresholds. Numerical distances cannot accept the edit. Root decides accept/reject/defer after actual renders. Accept only if ordinary-size aperture benefit is clear enough to justify measured width and no convincing new full-set/neighbor regression. Mild-blur benefit alone is insufficient.
