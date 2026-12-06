# Phase 96: replace the observer before another generation

Status: experimental correspondence implementation and simultaneous rewrite subproblem tested. NOT yet an accepted observer, NOT integrated into an end-to-end synthesis loop, no new alphabet. Existing independent Phase85/92 regressions untouched. All previous geometries are negative fixtures only. No packages installed.

## Research comparison and choice

| Approach | Evidence and strength | Failure mode for this project | Role |
|---|---|---|---|
| Human confusion matrices, Luce/Townsend choice model, multidimensional scaling | Direct behavioral responses, separates similarity from response bias; Townsend 1971, Gilmore et al. 1979 | Familiar identities, fixed fonts and presentation conditions; poor transfer to learned new orthography; MDS is descriptive, not a generator | Prior human data for calibration and eventual evaluation, not direct synthesis target |
| Optical templates, spatial-frequency/contrast sensitivity filtering | 1984 letter confusion study reports correlation .70 for filtered Fourier representations; Pelli et al. 2006 studies noise and contrast across scripts | Known-slot assumptions, contour correspondence and orientation blind spots; optimized templates can exploit observer | Keep independent contextual and blank/segmentation tests; do not reuse as only structural observer |
| General object CNNs | Janini et al. 2022: object-trained features outperform letter-specialized features in two conventional-letter tasks | Project history records poor transfer to unusual glyphs; feature layers correlated, scale dependence, learned natural-image priors | Auxiliary held-out benchmark when checkpoint/data available; not a primary gate |
| Contour matching, shape contexts, optimal transport | Belongie et al. 2001/2002 establishes point correspondence and regularized alignment; shape contexts capture point relations | Can match wrong parts, reward elastic over-alignment or be fooled by disconnected fragments; Chamfer many-to-one | Prototype rigid correspondence, balanced assignment, log-polar context; future regularized correspondence with unmatched-mass costs |
| Skeletal models, medial axis and part relations | Lowet et al. 2018, Ayzenberg & Lourenco 2019: skeletal relations predict judgments beyond superficial features | Thinning/medial axes sensitive to raster noise, spurious branches; graph edit distance lacks perceptual costs | Explicit structural comparisons, including long subpaths and negative-space correspondence |
| Bayesian generative skeleton | Feldman & Singh 2006: infer parsimonious latent generating skeleton; Destler et al. 2023: common-skeleton posterior better predicts novel-shape category choices than tested alternatives | Not yet a letter recognition or crowding model, posterior inference computationally expensive; model must handle arbitrary cycles, multiple components and filled regions | Strongest research direction for further structural model development. Current implementation is NOT a reproduction of this Bayesian model. |
| Bayesian compositional parts | Erdogan & Jacobs 2017 infer hierarchical 3-D parts; learned structural relations can outlast surface changes | Their 3-D block grammar inappropriate for unrestricted 2-D glyphs; arbitrary symbolic part definitions can be gamed | Use evidence for compositional matching, not fixed part families |
| Multiclass / crowding / contextual observers | Pelli 2006, letter crowding 2014, feature contingencies 2019; flanker similarity and feature pooling matter | Cannot infer real reading speed from isolated shape distances; direction-dependent errors and segmentation uncertainty | Independent primary fluency proxies: optical, lexical, blank, position, continuous context. All-rival structural risk is a separate diagnostic, not calibrated error probability |

Sources (primary papers):
- https://doi.org/10.3758/BF03213026 (Townsend 1971)
- https://doi.org/10.3758/BF03199852 (Gilmore et al. 1979)
- https://pubmed.ncbi.nlm.nih.gov/6238125/ (Fourier letter-confusion comparison)
- https://pubmed.ncbi.nlm.nih.gov/16808957/ (Pelli et al. 2006)
- https://doi.org/10.1371/journal.pcbi.1010522 (Janini et al. 2022)
- https://www2.eecs.berkeley.edu/Research/Projects/CS/vision/shape/belongie-iccv01.pdf (Matching Shapes, abstract indexed)
- https://pubmed.ncbi.nlm.nih.gov/29546555/ (Seeing structure)
- https://pubmed.ncbi.nlm.nih.gov/31249321/ (Skeletal descriptions)
- https://doi.org/10.1073/pnas.0608811103 (Feldman & Singh)
- https://doi.org/10.1037/rev0000412 (Destler et al.)
- https://pubmed.ncbi.nlm.nih.gov/28910127/ (Erdogan & Jacobs)
- https://doi.org/10.1016/j.visres.2014.02.001 (letter crowding)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC7781227/ (feature contingencies)
- https://doi.org/10.1037/0033-295X.96.3.433 (Duncan & Humphreys 1989; search similarity and distractor grouping, different from all-label recognition)

## What was tested

Raster-derived skeleton and contour points, isotropic centering/scale; sampled rotation/reflection alignment; bidirectional Chamfer and balanced assignment; long geodesic subpaths with coverage penalty; shape-context-inspired log-polar point correspondence; enclosed negative-space matching without a purity gate. All 630 pairs per set, 3 historical negative sets and 3 conventional controls, 3,780 total. No previous shape used in generation. Independent optical/lexical observers not replaced by structural evidence. No external model checkpoint downloaded. Distances and ranks do not represent human confusion probability.

Per-channel diagnostic threshold = 10th percentile of pooled conventional reference pairs. These are heuristic reference ranks, not a calibrated rejection criterion. Counter comparison only applies where both have counters; no fake distance or reward for missing channel. Threshold union flags 139/630 Phase95 pairs and 170/167/144 control pairs, so it is not a valid hard gate. The long-subpath evidence includes a coverage penalty and can be nonzero on an exact copy; it is not a metric. Duplicate checks are independent. Whole-shape normalization intentionally removes physical placement and scale, which must be evaluated separately. Sampled rotations, no continuous nonlinear deformation or probabilistic skeleton inference; thinning unstable under raster changes. Shape-context implementation is simplified, not TPS or full shape-context algorithm. Previous fixtures are selected judgments, not independently sampled ground-truth pair labels. The p/x/y group was not detected, and their geometry quality failures are not equivalent to all three being shape-confusable.

## Results

| Fixture | Pair flags / all pairs in named group | Group cohesion percentile vs 20,000 random groups of same size in same alphabet |
|---|---:|---:|
| Phase93 i/6/1 | 3/3 | 99.995% |
| Phase93 p/x/y | 0/3 | 26.66% |
| Phase94 user ring group (15 identities) | 47/105 | 99.99% |
| Phase94 g/m/1/4 | 5/6 | 99.19% |
| Phase95 j/x/4/5/6/7 | 6/15 | 97.71% |
| Phase95 c/d/v | 2/3 | 97.395% |

Group cohesion is the mean upper-envelope risk over pairs, where each channel's risk is exp(-reference percentile/0.2). Missing evidence contributes zero risk for that channel, not a separation bonus. Group percentile is descriptive, post hoc, not a p-value or a guarantee of human similarity. Smooth risk for optimization uses exponential distance divided by reference 10th percentile rather than rank plateaus. All-rival loads sum all 35 risks; optimize worst load, not average only. The reference controls themselves have similar worst loads; no evidence the proposed model achieves the needed separation between acceptable and unacceptable alphabets. More work needed on latent common-cause, branch salience and deformation robustness before promotion.

## Joint rewrite solver

`joint_step.py` constructs one simultaneous mixed-integer subproblem across all identities and their locally proposed graph rewrites. All pair interactions included. Enforce a worst-pair cap and minimize worst per-identity summed rival risk. No coordinate sweep, no permanent bank, no individual acceptance. Fresh alternatives must be constructed from the same partial incumbent. Solver validates chosen transaction before accepting it; time-limit status exposed. Synthetic 36-variable conflict test: every single-coordinate rewrite raises worst pair risk from .6 to .9; joint change lowers all 630 to .1, worst rival load 21 -> 3.5; HiGHS optimal. This is a unit test, NOT glyph-generation success or proof of global optimization. No integration with geometry, contextual optical constraints or continuous refinement yet. The current solver is only a local discrete rewrite subproblem; cannot be used as a substitute for joint construction from empty graphs. Full alphabet initialization must start with 36 unfinished graphs, and coupled geometric variables and conflict constraints must act from the first growth step. No separate completed glyph proposals chosen as a fixed catalog. Future continuous step jointly optimizes all geometry variables under independent optical, visibility and geometric constraints; never allow a structural gain to buy a recognition regression. Retain corpus frequency and context in actual generation, with density strictly secondary.

## Reproduce

Place these files in phase96/ under the existing Phase95 archive root. Existing phase92/regress.py, phase85 controls and prior negative geometry files are dependencies. No new font files included.

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase96/validate.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase96/group_risk.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase96/joint_step.py
```

`validation.json`, `matrix_*.npz`, `group_report.json` preserve all outputs. Keep the prior `similarity_audit.json` as a negative baseline. The active Phase95 generator was intentionally left unchanged, because activating the unvalidated prototype would repeat the historical failure. No candidate or claimed human improvement.
