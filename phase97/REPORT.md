# Phase 97: coupled synthesis and replacement observer

**Rejected all three candidates.** Fully learned English reading fluency remains primary; density secondary. No human reading superiority or density improvement is established. Phase96/REPORT.md retains the academic comparison and source links.

## Observer changes and validation

- `latent.py` extracts multiscale skeletal paths with intrinsic chord coordinates, partial correspondence and distinct shared/unmatched mass evidence. It is an approximate common-structure model, not a fitted Bayesian common-skeleton generative model.
- `combined.py` combines seven Phase96 channels and three latent-path channels using the maximum of continuous empirical reference-rank risks. `junctions.py` and `combined_junction.py` add two partial junction channels. Missing evidence produces no positive separation reward.
- On the user-rejected Phase95 j/x/4/5/6/7 group, Phase96 flagged 6/15 pairings; latent evidence alone flags 10/15, combined 12/15. Junction extension catches 3/3 c/d/v pairs and 62/105 named Phase94 ring-family pairs (Phase96: 47/105). The complete twelve-channel observer flags 249/630 Phase95 pairs, versus 217/230/205 of DejaVu Sans Mono, Liberation Mono and Noto Sans Mono. Worst accumulated rival risk is 26.13 in Phase95 versus 21.14/22.82/21.70 in the controls. These are reference-percentile comparisons, not human probabilities or validated acceptance thresholds. The same rejected examples informed development; not held-out proof. Three missed pairs remain; control flags are too numerous to interpret as failures.
- A newly confirmed defect: interpolation clips ranks to zero below the lowest control distance. The maximum risk saturates at 1, so improvements to already extreme pairs are invisible until they cross the reference minimum. 97001 has 3/630 saturated pairs (10-channel version); 97002 and 97003 each 10/630 (12 channels). The upper-tail extension does not fix this lower-tail issue. Future objective needs an unsaturated raw-distance tail and calibration independent of these fixtures. Do not just add more channels to an upper envelope.

## Construction and optimization

All runs initialize 36 empty programs and jointly choose primitive operations. Subsequent proposals are local graph operations against the same incumbent alphabet, including graph growth, new region/edge primitives and continuous node perturbation. No manual glyph identities, old glyph seeds, global finite bank, evolutionary population, sequential acceptance or coordinate sweep. Temporary alternatives are finite each transaction; this is not exhaustive global graph synthesis. The initial construction prior still favors simple strokes and filled regions. `solver.py` and `solver_strict.py` select simultaneous blocks; `solver_compact.py` uses a baseline-relative polynomial expansion (630 product variables for the binary case instead of 2520 pair indicators). Compact solver passes 36-way coordinated-change regression and ten exhaustive small search problems at zero MIP gap. Production solves have time/gap limits. `cut_generate.py` adds exact known-slot contextual constraints as localized no-good cuts over the particular target/rival/flanker choices; exact cuts agree with independent optical stress to <1e-10 in the test. Each accepted transaction rechecks exact selected-set context margins; floors are experimental and capped at the stated targets. Strict run prevents structural load/mean regression. Corpus weighting is an auxiliary proxy, not proof of English reading performance.

`refine_joint.py` jointly differentiates 144 affine geometry variables (translation, scale, rotation) across the whole alphabet. Finite-difference derivative checks agree within 6e-12. Native graph topology fixed in this step; not full node-wise continuous optimization. 97001 proposals invalid in geometry; 97002 validity-projected full trial improves exact sigma2.5 optical margin to .02197 from .01468, but increases worst rival load from 30.2993 to 30.3346. All trials rejected atomically. Surrogate improvements are not committed.

## Actual generated results

| Run | Rounds saved | sigma2.5 contextual minimum | Dominant-component errors | Native mean risk | Saturated pairs |
|---|---:|---:|---:|---:|---:|
| Phase95 95005 | previous | .02017 | 6 | not comparable | not measured |
| 97001 | 12 complete | .00461 exported | 3 | .5583 (10 channels) | 3 |
| 97002 | 7 checkpoint | .01467 exported | 0 | .7352 (12 channels) | 10 |
| 97003 | 6 checkpoint | .01816 native | not independently audited | .6510 (12 channels) | 10 |

97001 and 97002 complete independent full audits (including lexical, collision, optical and geometry tests): 630 copy + 36 blank regressions rejected, zero invalid/intersecting contours; 36/36 export topologies preserved. 97003 also exports 36/36 topologies correctly, but independent full optical/lexical/negative regression audits not run on that checkpoint. Do not equate native margins with exported margins. 97003 accepted 20, 19 and 19 simultaneous changes in rounds 4–6; rounds 2 and 3 rejected despite localized cuts. 97002 and 97003 manually stopped at saved checkpoints due to runtime and visual inadequacy, not convergence. All three charts visually rejected: repeated angular masses, stroke motifs, hooks and decorated loops. 97002's zero dominant-component errors partly reflects entirely connected glyphs, not superior recognition. 97003's chart still includes closely related slant bars and small rings. No qualifying alphabet.

## Next decision

Do not trust this observer for release. Replace its clipped extreme-tail scaling, test common-structure evidence independently of incidental placement and decorations, and validate on held-out unfamiliar-shape confusion data if available. A full Bayesian common-skeleton likelihood remains unimplemented. Preserve independent optical/lexical checks and structural hard constraints; no arbitrary glyph family quotas. Current search is genuinely simultaneous per transaction but still locally constrained and cannot prove maximal distinctiveness. Geometry exports and charts are provided as rejected experimental outputs.
