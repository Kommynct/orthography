# Phase 85: exact whole-token coverage and selection contract

All alphabets remain rejected. No new alphabet generated. This phase implements a replacement diagnostic evaluator and nondominated archive interface, not a validated human observer or production evolutionary search. No geometry constraints introduced. No capitalization, punctuation, rejected seed, or fluency-width tradeoff approved.

## 1. Exact rendered identity collisions

`context85.exact_gate` compares delivered raster observations of the 36 base glyphs and blank. A duplicate at the specified numerical sampling grid raises an exception before any objective is calculated. All 630 unordered pair copy counterfactuals are rejected, including through `archive85.evaluate`. This is an exact finite-observation identity check, not a continuous vector-equivalence proof or a threshold for human confusability. Distinct samples can remain human-confusable. No arbitrary near-duplicate cutoff has been added.

## 2. Complete word coverage without repeated image rendering

For linear finite-support Gaussian filtering, a rendered word is a sum of translated filtered glyph fields, including a blank. Store inner products G[d,i,j] for overlapping shifted fields. For a word field X, a substitution produces Y=X+delta. With E=<X,X>, s=<X,delta>, D=<delta,delta>, the normalized squared field distance is 2-2(E+s)/sqrt(E*(E+2s+D)). Handle zero-energy cases separately. Compute these terms from the overlap matrices without independently rasterizing every rival. `context85.py` compares against direct whole-field convolution and explicit full-render differences. Maximum recorded parity error < 2e-15. `edits85.py` extends cross-inner products to arbitrary equal padded lengths; max parity error < 3e-15. Numerical Gaussian widths 1.2 and 2.5 at pitch 29 are diagnostics, not human retinal constants. Constant white padding includes blur spill. Word energy normalization is contrast invariant away from numerical zero, but also length-dependent. No equivalence between its margins and a probability of human recognition.

Each scale evaluates all 37^3 = 50,653 ordered three-cell contexts, each with 36 other central rivals, totaling 1,823,508 directed comparisons including blank. Every pair receives its own worst contextual margin. This is a known-central-position substitution stress, NOT an open reader, contextual feature binding model, or natural prose.

Full retained word and strict numeric token tables, no rank/length truncation. Per-category counts:

| Category | Types | Directed actual substitution rivals | Unique insertion/deletion edges | Unique adjacent transposition edges |
|---|---:|---:|---:|---:|
| Words | 329711 | 1488906 | 333209 | 17566 |
| Strict numbers | 20202 | 273532 | 53740 | 9625 |
| Mixed | 2495 | 14654 | 2010 | 112 |

Total 352408 types, 1304808 unique within-category lexical edit edges (substitutions counted in both directions). Also all within-category nonlexical substitutions, not just real rivals. Pure-letter lexical substitutions cover all 325 letter pairs; strict numbers all 45 digit pairs; mixed 571 of 630. Independent balanced contextual stress covers all 630. No cross-category lexical edits included; no claim of all possible open text. Corpus audit uses all data, not pristine heldout test. For substitutions, report minimum per target, weighted by target occurrence count; for other edit edges report pair distances weighted by summed endpoint count, so metrics are not directly comparable. All comparisons assume left alignment, not unknown segmentation or fixation. No contiguous natural text or cross-token evidence.

## 3. Falsification of optical margins

At equal nominal pitch 29, rejected 83D uses advance 14; DejaVu 15, Liberation 15, Noto 13. Weighted 10th percentile closest actual lexical substitution margin:

| Design | sigma 1.2 | sigma 2.5 |
|---|---:|---:|
| Rejected 83D | .052185 | .018158 |
| DejaVu Sans Mono | .028944 | .009408 |
| Liberation Mono | .026962 | .010353 |
| Noto Sans Mono | .027554 | .007759 |

83D has obvious visual lookalikes, so even exhaustive optical lexical coverage is inadequate as a fluency or shape-acceptance objective. Worst all-context pair margin at sigma 2.5 is .004363 vs .004725, .003795, .003267 for controls. No universal improvement. Different physical cell widths affect normalized margins; no reading performance measured. Full metrics and edge results in context85.json and edits85.json. Avoid repeating this objective at larger budget as if solved.

## 4. New relational observer also fails

`relations85.py`: deterministic edge-energy samples, soft binned distributions of paired contour-normal relations to their joining chord and each other, at two scales. Whole shape, arbitrary topology; no prescribed stroke types. This is a coarse rotational/reflection relational stress, not a human equivalence law. Historical challenge AUC .713 (40), .603 (41), 1.000 (fresh); prior medial .783/.713/1.000 approximately. Previously inspected independent-task cross-script rating rho .531 (60 pairs, reconstructed glyphs); earlier learned descriptor .792. Named 83D pairs rank a/b 152, d/e 123, d/f 173, e/f 93, j/k 43, j/0 25, k/0 216 of 630. No meaningful generalization improvement; do not use this channel as a new fitness criterion. The earlier studies and fixtures are reused, not pristine validation. Pair histograms discard global correspondence/binding.

## 5. Replacement archive interface and regressions

`archive85.py` accepts only physically rendered diagnostic states. Exact duplicates are rejected at evaluator entry (630/630 tests). Preserves all directed pair margins including blank in each optical context channel, separate lexical statistics, actual advance and line pitch. Dominance requires componentwise improvement or equality in every dimension and strict improvement somewhere. Physical size is a real coordinate, not an exact-floating-point tiebreaker. No scalar rank, normalization by weak reference fonts, or automated final selection. Pareto membership is NOT qualification. Width may only determine a final selection once fully learned fluency equivalence or superiority has been established. Current archive does not perform generation, bound archive size, estimate human recognition, or qualify near-duplicates. It is an interface for controlled experiments and future qualified evidence, not the completed optimizer.

Tested artificial dominance fixtures: identical evidence with less width dominates; wider with better evidence remains a tradeoff. Also directly rendered the rejected 83D vector fixture at widths 12,14,16 and fixed pitch 29, intentionally distorting physical x extent as a layout-sensitivity stress. All three retained; worst contextual margins respectively .02109/.00359, .02462/.00436, .02773/.00508. These are NOT fresh alphabets or reused seeds. This demonstrates numerical physical sensitivity, not valid joint geometry optimization.

## 6. Next scientific step

Do not reinstate a stroke grammar or run unqualified proxy search. Need a frozen observer for unfamiliar cohesive configuration identity and position, with empirical directional confusion distributions under brief exposure and crowding; use disagreement-selected stimuli, including structurally similar angles and relative orientation, independent participants and families, explicit unknown. Prior human data and cross-script grouping alone have not validated that transfer. Develop a short response-level experiment or retrieve new appropriate evidence; compare against condition-only and old observers with held-out responses before allowing it to direct generation. Fully learned continuous reading speed, comprehension and comfort remain distinct later longitudinal validation. The new exact optical engine is an engineering regression and whole-word diagnostic, not the target observer.

## Reproduction

From project root (Phase72 base, subsequent updates through 84, retained source data, local controls):

```
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python orthography_phase85/context85.py --full
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python orthography_phase85/edits85.py
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python orthography_phase85/relations85.py
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python orthography_phase85/archive85.py
```

Context audit completed in 26 seconds on this CPU, including corpus indexing and four banks at two scales. No new dependency, font export, terminal test, or human fluency claim.
