# T001 independent visual and implementation review

2026-12-08. Read root `protocol/INITIAL.md`, `trials/T001_edit.py`, `tools/evaluate.py` and `tools/svg_inventory.py`. Opened and inspected all five requested figures: sampling_s, rivals_s, contexts, balanced_sequences and complete_alphabet. This is independent inspection by a second agent, not trained-human validation or a calibrated observer result.

## Decision

**Provisional acceptance supported.** At clear18/24px, local reinforcement gives the paired curved uprights a more even visible weight around their waists. The crossbar, terminal bends, open sides, overall bounds and broad identity remain apparent. All36 rival panels, mixed/repeated contexts and balanced sequence sheets showed no material new confusion attributable to this edit. In particular, s retains different large structure from8/h/o/3/m/w/x. Repeated-s runs already form a strong horizontal rhythm; no visibly worse segmentation was observed here. This bounded visual judgment does not establish worst-pair human errors, reading speed or sustained comfort.

Cost retained: approximately12% more ink area in the changed glyph and a visibly heavier middle. No balanced-width or vertical-footprint benefit is claimed. Do not promote the change solely because one coverage threshold produces fewer components.

## Independent checks

- Exactly one base path hash changed: s. All other35 remain identical.
- All62 true bounds, frozen case rectangles, declared advances and origins compare equal between frozen SVG and trial.
- Using the declared probe canvases/conditions, added coverage ranges12.026–12.134% at ordinary sizes/phases. No pixel lost coverage in any of the eight conditions, including both blur conditions.
- No clipping, inconsistent physical scale, hidden registration or contrast normalization was found in the inspected current figures/code.
- Full pair receipt30,240rows comprises three roles×two layouts×eight conditions×630pairs. R545 and immediate parent coincide for T001; role duplication is bookkeeping, not independent evidence.
- Triplets are enumerated to a file, not exhaustively rendered/reviewed. Receipt correctly distinguishes generated coverage from actual visual inspection.

## Stress10 interpretation

The0.5-threshold component count1→3 must remain recorded. However, trial grayscale coverage is everywhere at least parent coverage in this condition. Therefore the old surviving threshold component was not broken apart: additional pixels created separate above-threshold islands. Low-contrast links still exist in the grayscale rendering. The count change is neither a proven stroke-connectivity regression nor a measured reader error. This illustrates why topology counts cannot decide acceptance.

## Presentation correction

`rivals_s.png` contains parent24px, trial24px, then trial14px in each panel. Its header only says parent above trial. Add explicit row-size labels or a clear subtitle so the third row cannot be mistaken for another matched-size comparison. Other inspected image labels accurately identify their declared conditions.

## Loader guard correction for future SVG work

Current T001 uses the supported subset faithfully. However, `SVGInventory` checks only path-level transforms and one-path count. A later editor could add a base-group transform/style, non-path visible primitive, path stroke/opacity/fill-rule, or uppercase-use transform, while the parser silently ignores some of those SVG semantics. Reject unsupported visible attributes/children or implement them before accepting such edits. Current SVG contains none, so no existing pair result needs recomputation merely for adding guards.
