# Strong comparator layout protocol

2026-12-08. Descriptive geometry and rendering only. Current SVG supplied by --svg; frozen R545 always included. No assignment, final-spacing or font-building work.

Roster: current equal400/natural; R545 equal400/natural; Nimbus Sans Narrow; Roboto Condensed; Liberation Sans; Liberation Serif; Source Serif4 weight400 at optical sizes8/12/20; DejaVu Sans Mono; Elian Bitmap Serif. Source Serif instances use fontTools getGlyphSet(location) and matching HarfBuzz variation settings, without writing font binaries. Every requested optical size remains reported.

All vector coverage uses inherited Agg renderer with native antialiasing and snapping disabled. Phase(.375,.25), black on white, no blur. Body references14/18px under both median26 and median36; candidate retains frozen600-unit reference in both. Comparator reference is median true outline height of lowercase26 or base36. These are physical normalization conditions, not matched reading performance. Text line baselines and scale stay fixed within a panel; no per-glyph fitting or registration.

Balanced metrics give every base identity equal weight: mean/min/max advance, mean/min/max ink width and height, base/case envelope, space width and declared pitch. All36 forms in fixed order are rendered as an equal-frequency sequence. Proportional control kerning remains active in shaped strings; single-glyph balanced metrics are unkerned intrinsic advances.

Conditional metrics preserve provisional English mapping: exact required lower/upper/digit specimen and original307-character development paragraph. Report shaped advance, exact vector ink extent, space contribution, greedy whitespace wraps at500px, nominal line pitch, nominal block height and actual wrapped ink bounds. No assignment optimization or English-frequency feedback. Existing source hhea pitch is descriptive, not asserted optimal. Candidate nominal pitch remains1120units.

Dotsies remains the supplied archived letter-only image and previously measured1613.38px native paragraph advance at14px median26. Binary unavailable; no redraw, invented digits, new rendering or cross-pipeline equality claim. Its485-unit median-letter height and809-unit grid extent remain a normalization caveat.

No optical recognition score, probability, WPM conversion or winner declaration. Inspect complete figures for clipping and missing case/digits; preserve unfavorable normalization results. Script records source hashes, variation state and numeric results for rerunning after accepted geometry changes.

## T009 p-foot trial snapshot

Input `trials/T009/T009_p_foot.svg`, SHA-256 `5d88ae4148d7f345f7e80025322f027a7bcc26654475798dfcbaf51a09a6b710`. Unaccepted trial at render initiation; do not label R554. The source includes the R553 cumulative geometry plus the separately preregistered T009 p-foot shortening. Original x is retained. This directory preserves both R550 and R553 comparison archives. Conditions, controls, source files and renderer are unchanged. All analysis and artifacts remain local; no Git or upload action is performed.
