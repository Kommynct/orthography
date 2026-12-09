# T009: shorter projecting foot in neutral p

**Provisionally accepted locally as R554.** Publication remains paused after automatic approval review rejected the earlier R552 core package. No R554 Git commit exists yet. Immediate parent is R553; frozen R545 remains unchanged.

## Hypothesis and exact edit

The right foot alone set p's maximum x coordinate. Shortening that projection could remove unnecessary width while retaining the arch, two stems, open interior and asymmetrical foot. The [prior protocol](PROTOCOL.md) specified one 30-unit change, primary conditions, rivals and rejection criteria before editing or viewing comparative results. No magnitude sweep or English-frequency weighting occurred.

Change the single path command `H374` to `H344`. Every other coordinate is identical. Stem thickness remains64.10527 units; foot thickness85.6363; y bounds−38..604.2719. Natural origin remains0, with26-unit bearings. Natural advance follows width+52; equal advance remains400. Existing C001 capitalization derives the shorter P bar without changing its x position, y position or100-unit thickness.

| Measurement | R553 | R554 | Interpretation |
|---|---:|---:|---|
| p ink width | 348 | 318 | −8.620690% |
| p/P natural advance | 400 | 370 | −7.5%;0.9px at18px/600 units |
| Foot projection beyond right stem | 100.73684 | 70.73684 | −29.780565%; weaker terminal signal |
| Filled base area | 94683.217560 | 92114.128560 | −2.713352% |
| P marker width | 333.347368 | 303.347368 | −8.999621% marker area |
| Balanced mean36 natural advance | 390.467468 | 389.634135 | −0.213419% |
| Natural repeated-p outline clearance | 52 | 52 | Saved width spent in advance |
| Equal400 repeated-p clearance | 52 | 82 | Extra whitespace, not a recognition benefit |
| Full62 vertical envelope | 929.7544 | 929.7544 | No vertical saving |

Against frozen R545's balanced natural mean392.967468, cumulative saving is0.848247%. No per-glyph scaling, independent registration or larger physical presentation was used. Width and area are verified geometric measurements; they do not establish equal reading performance.

## Actual rendered review

Root inspected full36 rival sheets at natural18 and equal24, primary foot/case contexts, all four14px phases across base or case pages, native sampling, balanced variable-length strings, strong Latin controls and complete alphabet. The independent reviewer inspected26 named PNGs, including both layouts at18/24, all four14px phases, case sequences, full36 rivals, variable-length sequences, controls and blur. Exact reviewed-file hashes appear in [independent audit](INDEPENDENT_AUDIT.json) and ROOT_REVIEW.json. Generated schedules are not evidence that every possible sequence was visually inspected.

At ordinary18/24px, the shorter foot remains visibly attached and projects beyond the right stem. The arch, opening and stroke thickness survive unchanged. Reviewed p/i, p/n, p/b, p/q, p/u, p/l, p/r and other inventory contexts show no material new structural collision. Repeated natural p remains segmented. P retains a detached, visibly owned bar in the inspected alternating-case, repeated-capital and identifier probes. These observations support bounded provisional acceptance, not further shortening.

Costs remain visible. The foot is less salient, especially under blur, and P has less capitalization signal. A human peripheral-recognition cost could exist despite the retained whole-form differences. Clear18 coverage area decreases85.231369→82.921570px². Threshold component counts are unchanged in all recorded conditions, including pre-existing blur14/.75 fragmentation and stress10/.75 disappearance. Such thresholds are unvalidated diagnostics, not perceptual outcomes.

Raw pair differences also move unfavorably: at clear18 equal400, i/p102.831375→100.521576, b/p117.352943→115.623535, p/q99.407845→99.317650, and g/p97.647064→95.337257px². Other pairs increase, including l/p62.231373→63.309807 and n/p90.117645→91.572556. Neither direction predicts recognition probability. The full30,240-row table and diagnostic summary retain these conditions; no aggregate optical score selected the edit.

## Scope, promotion and limits

Only p's base path, p/P natural advance and P's derived marker width change. Mapping, all other35 base paths, y bounds, origins, line pitch, punctuation policy and generic case mechanism remain fixed. [PROMOTION.json](PROMOTION.json) verifies248 exact native raster matches between the evaluated candidate and accepted R554 (all62 identities, two layouts,18/24px). Promotion changes revision/title metadata only.

Candidate SHA256: `5d88ae4148d7f345f7e80025322f027a7bcc26654475798dfcbaf51a09a6b710`.

Accepted R554 SHA256: `8fdb642b68a144b7236bda4312001ffd3aa9e757e439be9d521be6ff17a6bc17`.

Published evidence motivating whole-inventory and neighbor review is reused from [EVIDENCE.md](../../protocol/EVIDENCE.md): Wiley/Rapp on inventory-relative distinctiveness, Coates/Bernard/Chung on feature migration and masking, Oderkerk/Beier on width and peripheral recognition, and Yu et al. on spacing. Transfer to this script is an engineering hypothesis. No trained-reader speed, accuracy, comprehension, comfort or sustained-reading advantage has been demonstrated.

## Reproduction

Run `python trials/T009/build.py`, `python tools/evaluate.py accepted/R553.svg trials/T009/T009_p_foot.svg --changed p --output trials/T009/evaluation`, then `python trials/T009/render.py` from the experiment directory. These recreate candidate geometry, raw diagnostics and native comparison figures. Replay to a fresh directory when preserving an earlier run. Comparator instructions and both normalization conditions are in comparators/REPRODUCTION.md. No production font is created.
