# Phase 91: geometric program synthesis replaces level-set generation

Archive note: this historical report describes the full experiment. The lean Phase92 handoff omits superseded generators, intermediate charts/logs, and duplicate renderings; those remain in phase91_results.zip. Current reproduction instructions are RUN.md.

## Status
Implemented and executed a hybrid discrete/continuous generator from scratch. Candidate 91006 is the most promising completed experiment in this phase but remains visually rejected. No evolutionary search, previous glyph seeds, or hand-drawn identity shapes. No new human data, no human-fluency or density superiority claim. Primary goal: maximize fully learned English reading fluency, accuracy, comprehension and comfort, at comfortable as well as small sizes; minimize monospace advance/area only after primary non-inferiority. 36 base identities; uppercase overline, punctuation and style compatibility remain deferred.

## Implementation
- `synth.py` constructs independent geometric programs consisting of continuous planar graph vertices and straight or single-bend cubic edges. Growth operations include vertex addition, edge/cycle closure, and optional disconnected components. General regular cycle construction and an orthogonal/diagonal direction prior are sampling heuristics, not fixed glyph families or a coordinate grid. Constant physical stroke width and round caps are a deliberately restricted initial subgrammar; filled regions, varying stroke widths and general smooth multi-edge tangent constraints are not yet implemented. No identity templates.
- Preselection geometry constraints: cell clearance, minimum chord length, minimum junction angle, separation between nonincident edges, minimum component area and counter area. Validation uses sampled curves and Shapely, not an exact analytic certificate. The final pool uses an ink-area floor approximately equal to Liberation Mono's minimum at 15 x 29, not a validated absolute human visibility threshold.
- Select all 36 jointly through multistart greedy max-min independent-set search and deterministic one-for-one replacement, not evolution. Conflict distances use normalized shape, physical cell, nuisance transformations, reflection stress (not categorical equivalence), and dominant-component recognition. This is heuristic finite-bank search, not exact CP-SAT or an optimality guarantee. Program complexity enters weakly in local selection; assignment no longer rewards low edge count. No imposed component/counter quota.
- Label assignment uses corpus-weighted lexical substitution similarity and adjacent-cell optical overlap, with separate numerical-frequency contribution (0.1 coefficient, unvalidated). Deterministic pair swaps decrease surrogate cost. Full corpus retained for independent audit; assignment surrogate is not full token loss. No contiguous prose corpus or calibrated crowding model.
- `refine.py` differentiates through parametric stroke coverage and contextual optical/word losses, updates actual coordinates and curve bend parameters in a bounded neighborhood, and holds exact straight edges straight. Original graph topology is fixed during refinement. Periodically checks crisp geometry, reverts invalid per-glyph proposals, exhaustively recomputes optical contextual minima, retains a checkpoint only when those minima improve jointly without material loss of normalized pair separation. This is not a converged constrained solver; sampled active-context set is fixed during this short refinement. Gradient check is for renderer only, not through the discrete validation and acceptance operations. Not all intended structural/contextual metrics are used as crisp acceptance constraints.
- `programs.json` and `program_chart.svg` contain exact editable centerline programs. `alphabet91.json` and `alphabet91_layout_correct.svg` contain fitted filled cubic contours for compatibility with the legacy audit. Native stroke geometry is authoritative, filled contours have small approximation error. Exported outlines audited independently, not only relaxed render.

## Runs
- 91001: whole-graph random Delaunay/tree proposal, 1,500 eligible programs. Rejected: severe sparsity, rotated lines, hooks. Whole-graph rejection biased against complex graphs. `synth_first.py`.
- 91002: incremental constraint-satisfying growth, 1,300 programs. Rejected: arbitrary angled hooks and junctions, repeated branch forms. `synth_second.py`.
- 91003: general regular cycle birth and preferred geometric directions, 1,600 programs. Rejected: small ink and repeated directional cues. `synth_third.py`.
- 91004: 1,800 programs; selection completed, process timed out before assignment/export. No alphabet saved. Logs preserved.
- 91005: visibility floor and dominant-component stress, 850 eligible programs / 1,016 attempts. Selection minimum .18256, q10 .21493, mean .31482; assignment surrogate .67392 -> .51407. Still repeated branching forms. Final `synth.py`.
- 91006: continuous refinement of fresh 91005 graphs (not independent seed). Selected step 15 checkpoint: crisp worst contextual margins .08020 -> .09793 and .02105 -> .02691; normalized direct pair separation .19467 -> .20014. 10 invalid glyph proposals reverted at that checkpoint. Later steps worsened other criteria or had more reverts. Directional finite-difference absolute error 9.41e-14 for sampled renderer. Actual contours: 666 cubic segments, max mean absolute coverage error .00236 at 16x physical scale, zero topology discrepancies.

## Independent results (engineering diagnostics only)
Layout: 15 advance x 29 pitch, equal to rounded DejaVu Mono and Liberation Mono reference. Noto has 13 advance at 29 pitch. Phase 90 90010 uses 15 x 29. No density frontier.

| Diagnostic | Phase90 90010 | Phase91 91006 | DejaVu Mono | Liberation Mono |
|---|---:|---:|---:|---:|
| Filled cubic segments | 2928 | 666 | not counted | not counted |
| Components | 52 | 36 | 39 | 39 |
| Counters | 6 | 6 | 14 | 14 |
| Worst width CV | .284 | .196 | .275 | .253 |
| Worst deformation skeleton distance | .135 | .137 | .067 | .084 |
| Dominant-component errors | 0 | 0 | 1 | 0 |
| Phase85 optical minimum, sigma 2.5 | see previous audit | .02692 | .00472 | .00379 |

All 630 copy replacements and 36 blank replacements rejected. No sampled self-intersections or contour intersections. Exact optical audit evaluates every 37^3 context against all alternatives at two blur scales, repeated at subpixel phase and doubled resolution. Full corpus substitutions and real lexical edits evaluated at both native blur scales. `audit.json` retains matrices, per-identity diagnostics, and conventional controls. Sampled curve/geometry tests are not mathematical guarantees. Optical engine assumes known slots; numerical distances are not fluency. Corpus audit on this candidate only; controls have contextual/shape diagnostics, not full corpus reevaluation in this phase.

## Visual failure and next algorithmic work
Actual chart/specimen has much cleaner, coherent strokes, no detached fragments, and less random edge noise. Nonetheless repeated branching motifs (g/n/9, p/e/z) and small bent paths (d/j/w/5) remain visible, many forms are angular and some look like rotated or perturbed relatives. Median ink area 58.21 vs DejaVu 81.57 at same advance/pitch. Clean lines alone do not make a superior orthography. The finite-bank max-min selection still rewards contrast/position and direction more than robust relational features; a graph representation does not by itself solve the observer problem. Orthogonal/diagonal prior also creates a concentration of similar corners. Continuous refinement can break exact geometric alignment and has many invalid proposals; use equality-tied variables for intentional alignments, constrained trust-region or projected SQP, and reevaluate all active constraints on crisp output. Broaden grammar with exact tangent-continuous curves, constructive filled regions, and feature-bearing graph operations. Joint synthesis should explicitly search over graph rewrites under adversarial graph-feature correspondence and fragment loss, not only select from a fixed proposal bank. Do not impose arbitrary graph family quotas or simplify every glyph to equal complexity. Preserve frequency-aware contextual and visual-span objectives, and only sweep advance once a genuinely promising reference-width bank exists. No prior rejected design as fresh generation seed.

## Reproduce
Run from archive root with Python, NumPy, SciPy, PyTorch CPU, scikit-image, Shapely, Pillow, CairoSVG, cairocffi, fontTools and system fontconfig with DejaVu Sans Mono, Liberation Mono and Noto Sans Mono. Existing installed packages were used; no new dependencies downloaded. Corpus data preserved. Exact numerical output may vary by library and system font versions. The finite-difference direction is randomly sampled and not seeded; graph proposal randomness is seeded.

```
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python phase91/synth.py --seed 91005 --pool 850
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=3 python phase91/refine.py phase91/91005 phase91/91006
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=3 python phase91/audit.py phase91/91006 --full
```
The Phase89 and Phase90 Python dependencies included here are retained for diagnostics and contextual loss, not generation. The older START_HERE.md algorithm prescription is superseded. `RUN.md` in this phase package gives current reproduction instructions.
