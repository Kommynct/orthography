# R556 strong comparator snapshot protocol

Prepared before R556 promotion confirmation and before this snapshot's measurements or renders. Run only after root confirms `accepted/R556.svg`. Record the confirmed exact source hash before rendering. Work stays in `evidence/comparators_R556/`; prior R550, R553 and T009/R554 snapshots remain intact.

This repeats `trials/T009/comparators/PROTOCOL.md` and the existing `tools/compare_controls.py` conditions without new scoring, rules, controls or optimization. The earlier T009 snapshot remains a measured R554 geometry reference through its recorded promotion equivalence. R555's h change and the prospective R556 r change are cumulative source changes, not new comparator parameters.

## Fixed roster and rendering

Thirteen states: current equal400/natural; frozen R545 equal400/natural; Nimbus Sans Narrow; Roboto Condensed; Liberation Sans; Liberation Serif; Source Serif4 weight400 at optical sizes8/12/20; DejaVu Sans Mono; Elian Bitmap Serif. Existing font files remain read-only. Source Serif uses fontTools `getGlyphSet(location)` and matching HarfBuzz variation coordinates, without writing font binaries. Every optical size remains reported.

All vector coverage uses the inherited Agg renderer with native antialiasing and snapping disabled. Phase(.375,.25), black on white, no blur. Body references14/18px under both median26 and median36; R545-derived geometry retains its frozen600-unit reference in both. Comparator reference is median true outline height of lowercase26 or base36. These are physical normalization conditions, not matched reading performance. Text line baselines and scale stay fixed within a panel; no per-glyph fitting or registration.

Balanced metrics give every base identity equal weight: mean/min/max advance, mean/min/max ink width and height, base/case envelope, space width and declared pitch. All36 forms in fixed order are rendered as an equal-frequency sequence. Proportional-control kerning remains active in shaped strings; single-glyph balanced metrics are unkerned intrinsic advances.

Conditional metrics preserve provisional English mapping: exact required lower/upper/digit specimen and original307-character development paragraph. Report shaped advance, exact vector ink extent, space contribution, greedy whitespace wraps at500px, nominal line pitch, nominal block height and actual wrapped ink bounds. No assignment optimization or English-frequency feedback. Existing source hhea pitch is descriptive, not asserted optimal. Candidate nominal pitch remains1120units.

Dotsies remains the supplied archived letter-only image and previously measured1613.38px native paragraph advance at14px median26. Binary unavailable; no redraw, invented digits, new rendering or cross-pipeline equality claim. Its485-unit median-letter height and809-unit grid extent remain a normalization caveat.

## Integrity and review

Expect52 metric conditions and260 render receipts. Verify zero boundary ink and all220 frozen/control receipts invariant against the prior reviewed R550 and T009/R554 snapshots. Compare current measured dimensions with the T009/R554 reference, while keeping any geometry-only h change distinct from width-changing r geometry. Preserve exact source labels and hashes.

Inspect actual strongest-control specimens and paragraphs at14/18px under both normalizations, and all changed current equal/natural panels for missing/clipped base, uppercase or digit rows. Readable52-condition summaries and native-pixel crops may reuse `evidence/comparators_R553/make_review_artifacts.py` without changes. Crops must not resize or rerender glyphs. Retain unfavorable conditions and exact vector versus nominal footprint distinctions.

No optical recognition score, probability, WPM conversion or winner declaration. No human-performance inference follows from width or matched body heights. This snapshot updates comparison evidence for accepted geometry; it does not set geometry acceptance or optimize layout.

## Reproduction after confirmation

From the manual experiment root:

```sh
python -B tools/compare_controls.py --svg accepted/R556.svg --output evidence/comparators_R556
```

```sh
python -B evidence/comparators_R553/make_review_artifacts.py --directory evidence/comparators_R556
```

Input hashes, Source Serif axis states, paragraph hash and phase are recorded by the unchanged tool. No dependencies, source fonts, production font, active/shared geometry, Git state or uploads are changed by this task.
