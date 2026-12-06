# Phase 109: experimental synthesis and attribution audit

## Decision

All three new alphabets are rejected. They are observer counterexamples, not production seeds. The earlier Phase 104 comparison baseline and Phase 108 ineligible four-identity working state remain unchanged. No previous acceptance policy has been replaced.

The user specifically requested an illustrative alphabet before resuming the overhaul. Three complete 36-identity experiments were run; the displayed preview is 109003. It does not demonstrate improved human reading fluency. The chart has 36 base identities; the three-line specimen shows the provisional uppercase overline for comparison only, not a tested case system.

## Joint construction

`preview.py`, `robust.py`, and `crisp.py` optimize coordinates, gates, stroke radii, quadratic handles, end caps, region faces, and optional marks for all 36 labels together. Each seed starts with all hard gates closed and fresh independent latent coordinates, never a previous shape or an alphabet bank. Warmup uses continuous gates; later iterations use discrete forward gates with relaxed derivatives. Every pair participates in the proposal objectives. These are local gradient-based exploratory programs, not certified feasible or unrestricted discrete structural solvers: the first two runs use five vertices per glyph; the third uses six. Filled regions are unions of triangle primitives. English label frequencies are not used in these preview objectives. The 15 x 29 common cell is fixed; density is not optimized. There is no manual per-glyph selection or editing. All 36 coordinate blocks change in all three runs.

109001: 150 steps. Centered rotation/reflection-normalized silhouettes, approximate optical separation and visibility. The result exploits sparse, repositioned dots and narrow faces; minimum native area is only 9.9072. All 36 native programs were saved.

109002: 180 steps. Adds subpixel sampling, transform search including translations and relative scale, component-aware resemblance and sampled contextual flankers, and nondegenerate-face penalties. The result remains repetitive and multipart. Independent Phase 108 whole-outline comparison flags only 10/630 pairs despite visibly inadequate structures.

109003: 200 steps. Adds crisp forward coverage with straight-through derivatives, bounded quadratic geometry, augmented residuals and stronger individual visibility and region-size targets. This eliminates much of the soft coverage overestimate, but the proposal is not feasible and the final geometry remains unacceptable. All three runs have one native enclosed counter; connected-component totals are 73, 65 and 66. Repeated bends and circular marks replace the earlier ring family. There is no connectivity or ring-count acceptance quota.

### Matched-checkpoint replay

`replay.py` loads the exact stored parameters, rebuilds the native polygons, and compares them with the corresponding forward coverage, averaging the two alternating phases for runs 2 and 3. Native area reproduces exactly for every glyph. Units are square cell-coordinate units, not normalized fractions.

| Run | Minimum native area | Minimum forward area | Mean absolute area discrepancy | Maximum absolute area discrepancy |
|---|---:|---:|---:|---:|
|109001|9.9072|25.5676|5.1548|19.8875|
|109002|27.6842|38.5647|3.4093|13.0893|
|109003|42.6588|42.5000|0.7043|3.7459|

Crisp sampling improves numerical agreement, but it remains approximate (not the exact polygon-area evaluator of Phase 106). No human calibration of visibility targets, residual caps, or relative loss terms. A sum of proposal losses is not an acceptance policy. Sampled flankers and component estimates in the gradient objective are not exhaustive observer evaluation. The final 109003 proposal has positive residuals.

## Independent exported-geometry audit

`audit.py` uses the retained Phase 85/89 optical and shape observers and the complete Phase 108 bidirectional whole-outline registration. The sampled swept geometry is exported as straight cubic segments representing polygon edges; the curves stored in programs are the construction primitives, not an analytic exact swept-boundary export. This is editable geometry but not an optimized smooth-contour or production font export.

| Diagnostic | Phase 99 | 109002 | 109003 |
|---|---:|---:|---:|
| Aligned worst optical margin, sigma 2.5 | 0.01399556 | 0.07568928 | 0.08840083 |
| Dominant-component recognition errors (historical shape observer) | 0 | 27 | 21 |
| Connected components | 36 | 65 | 66 |
| Enclosed counters | 15 | 1 | 1 |
| Whole tolerant-area flags (of 630) | 348 | 10 | 15 |
| Exact collision regressions | 666 | 666 | 666 |
| Native/export topology mismatches | -- | 0 | 0 |

The dramatic gains in aligned optical margin and whole-outline flags are misleading as overall design measures. Dominant-component failure and the rendered chart show that the optimizer exploited spatial arrangement and disconnected fragments. Full uncertain-position envelope, full lexical audit, four-style behavior, and human reading evaluation have not been performed for these rejected previews. No superiority claim. 109001 is retained as an earlier negative fixture; only 109002/109003 receive this complete independent quick audit.

## Resumed observer overhaul: mass-attributed parts

`attribution.py` partitions native ink among maximal degree-two medial chains, with original polygon components represented separately. Boundary-sampled medial graphs use the Phase 107 extractor. Voronoi cells from sites on the chains are clipped to original ink; each cell has one owner. Graphless components retain their actual polygon as a region atom, not a zero-evidence result. One-to-one mass-weighted matching prevents one atom from explaining multiple independent atoms. Local matched-shape, original-mass coverage, graph-attachment agreement, same-component agreement and dominant motif strength are stored separately. Missing attachment evidence is unknown. Independent part alignment is a motif recurrence diagnostic, not a coherent whole-glyph confusion claim. A separate calculation uses the SAME existing Phase 108 transform to compare attributed native parts and their attachments; independent local alignments do not enter that calculation.

Synthetic tests: rearranged identical components score 1; one component matched against two equal copies can explain at most 0.5 of shared original mass. Four synthetic partitions conserve ink. Across nine banks, 2,716 attributed atoms and 5,670 unordered glyph pairs were evaluated. Maximum polygon partition area discrepancy is 5.4001e-13 and maximum overlap discrepancy is 3.6948e-13 cell-area units.

| Bank | Component motif flags | Medial atom flags | Coherent medial overlap flags |
|---|---:|---:|---:|
| Phase 93 |45|42|24|
| Phase 94 |136|63|55|
| Phase 95 |227|122|117|
| Phase 99 |487|152|247|
|109002|32|27|3|
|109003|58|61|5|
|DejaVu Sans Mono|64|68|65|
|Liberation Mono|100|64|79|
|Noto Sans Mono|32|58|51|

Flags use the experimental 90th percentile of conventional reference comparisons, leave-one-font-out for controls. These are not human error rates or meaningful calibrated pass/fail thresholds. For 109003 the union of the three new channels flags 99/630 pairs, of which 90 were not flagged by the whole tolerant-area channel. For 109002 the union flags 56, 53 not previously flagged. The new evidence exposes additional repeated components/parts, but conventional controls also show substantial motif reuse, and the aggregate counts are not sufficient to distinguish bad repetition from acceptable use. Medial partition and alignment sampling remain approximate and one-to-one matching is sensitive to subdivision, missing branches, and relative scale. No observer promoted to acceptance. Full Bayesian common-cause inference remains unimplemented.

## Next

Treat 109001--109003 as independent adversarial regression fixtures. Before another production attempt, improve native correspondence to support coherent multi-part matches across chain subdivisions, including attachment relations, persistent distinguishing information and common-family templates. Introduce exact or robust partial-attenuation recognition constraints so small marks cannot carry disproportionately fragile distinctions; allow useful disconnected geometry. Test whether proposed witnesses preserve intended discrimination across rendering and position uncertainty. Integrate native constraints into joint construction and hardening, not merely weighted proposal scores or downstream audits. Avoid fixed topology quotas, similarity threshold fitting to individual historical examples, seed reuse, or aesthetic uniformity objectives. Retain all historical regression tests and the original fully learned fluency-first hierarchy.

## Reproduction

From the extracted archive root:

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python phase109/preview.py --seed 109001 --steps 150
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python phase109/robust.py --seed 109002 --steps 180
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python phase109/crisp.py --seed 109003 --steps 200
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 python phase109/replay.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase109/audit.py phase109/109002 --whole --workers 2
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase109/audit.py phase109/109003 --whole --workers 3
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=1 python phase109/attribution.py
sha256sum -c SHA256SUMS_PHASE108
```

Use a separate output directory for new runs. Audit files are derived from the saved final geometry. Attribution skips saved bank matrices; delete only the corresponding generated matrices to recompute them, and preserve the original results. The historical archive's 855 integrity entries all verified unchanged. Exact replay depends on the same runtime and geometry libraries. The included chart/specimen and parameters are authoritative checkpoints; generation traces record proposal values before optimizer updates, so the replay rather than the traces establishes matched-checkpoint coverage error.
