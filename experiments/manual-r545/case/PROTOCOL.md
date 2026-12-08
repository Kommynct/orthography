# R545 generic capitalization exploration

Frozen before comparative renders on 2026-12-08. Exploratory engineering, no trained-reader observations or calibrated recognition model. Base mapping and lowercase geometry stay fixed. No mechanism is installed as the authoritative uppercase design.

## Conditions and hypotheses

All dimensions in 1000-UPM R545 coordinates. Native vector rendering uses the archived fontTools/Agg pipeline, baseline and phase retained; no per-form rescaling/recentering. Equal400 and provisional natural layouts are both rendered. Natural layout translates each base and its marker by `26-xMin`, then uses `xMax-xMin+52`; digits follow the same rule. A case marker extending beyond its natural cell is reported rather than hidden by extra spacing. Space stays400. Size uses frozen600-unit median base height.

| Mechanism | Exact construction | Hypothesis and regressions to inspect |
|---|---|---|
| frozen_overline | Exact retained SVG rectangles | Reference; broad mark conspicuous, dense runs may resemble continuous decoration. |
| common_overline | Frozen rectangle dimensions, all bottom y788 | Shared cap line may simplify case search; larger mark/body distance for short forms may weaken ownership and raise shorter capital words. |
| short_overline | Width160,height80, centered in base ink bounds, bottom true top+75 | Larger inter-mark gaps may help ownership; less case ink and thinner bar may weaken case detection. |
| dot | Filled circle diameter110, center on base ink midpoint, bottom true top+75 | Compact isotropic marker avoids horizontal rail; less ink, existing dot-bearing shapes and punctuation may confuse ownership. |
| attached_overline | Frozen overline plus width60 vertical bridge, from sampled highest boundary point minus30 to bar bottom | Continuous mark/body connection may clarify ownership; new branches, counter intrusions and broad silhouette changes may hurt base identification. Highest point sampled deterministically at257 t positions per SVG segment; sampling affects bridge selection only, not original outline. |
| vertical_scale | Every uppercase body scaled1.15 vertically about y0; no added mark | No detached ownership or extra width; case relies on relative height and may be weak for short forms or in isolated mixed-size environments. Scale is a case experiment, not a base-inventory edit. |

Generic weight cue is deferred: raster dilation would not be an authoritative geometric offset, and bold styling would require separate case/style evaluation. Detached side/under marks would consume horizontal/vertical space or interact with punctuation/descenders; no advantage is assumed without later trials. No base is reshaped to accommodate any mark.

## Rendering and measurements

- Complete lower/uppercase inventory chart at24px base body; required three-line specimen at18px.
- Mixed-case, same-identity repeats, confusable-base mixed sequences, variable-length neutral identifiers and punctuation interaction rows at18px and14px. Sizes describe saved native pixels, not assumed comfortable angular sizes.
- Clear rows dominate;14px/sigma0.65 stress rows supplementary. Phases(0,0) and(.375,.25) recorded in case footprint measurements.
- Conventional Latin case comparison in Roboto Condensed, Noto Sans and Source Serif4 (default optical setting explicitly recorded) at same median26 body height; not matched reading performance.
- Exact continuous advance, capital ink bounds, added vertical extent, case-mark width/gap, native added-ink coverage, nonzero marker pixels, identity body unchanged flags. These are geometric/rendering measurements, not recognition scores.
- Inspect complete alphabets and target sequences before judgment. Record benefits, unfavorable conditions and uncertainty separately. Candidate promotion requires clearer case ownership without visible ordinary-size loss of base identity or new collision, plus explicit acknowledgment that case accuracy is unmeasured.

## Evidence boundary

Arditi & Cho2007, *Letter case and text legibility in normal and low vision*, DOI10.1016/j.visres.2007.06.010, reports size-dependent conventional-case results with physical-size confounds. Kinoshita et al.2021, *Letter identity and visual similarity in the processing of diacritic letters*, DOI10.3758/s13421-020-01125-2, demonstrates asymmetric masked priming for added/absent features. Neither supplies R545 case-error rates or favors a generic mechanism. Archived full-report feature-migration evidence motivates mark ownership inspection. Source records and claims are retained in `SOURCES.json`.
