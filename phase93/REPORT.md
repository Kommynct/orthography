# Phase 93 — joint geometric program optimization

## Decision
Experimental candidate 93005_vector is the latest and visually less fragmented whole set. It is **not a release candidate**. No claim that it is superior to learned Latin reading. The fixed 15 x 29 advance/line pitch is unchanged: no density gain measured. Uppercase, punctuation, font binaries, four styles and human trials deferred according to the active specification.

## Architecture
Previous sequential construction froze early shapes while later glyphs tried to avoid them. All 36 initial programs here are independently constructed before the first objective evaluation; no shape is accepted based on construction order. Every iteration proposes rewrites and continuous coordinate/width/region parameters for every glyph against the same current set. A multichoice block subproblem evaluates the 630 unordered pairs (plus directed corpus/adjacency terms), including proposed/proposed interactions, and accepts a coupled update only if the set objective decreases. No glyph freezes. The solver tries whole-set and partial blocks and coordinate descent on discrete choice indices; this is not an exact global constrained solver, nor a simultaneous gradient update of all continuous parameters. No population/genomes or fixed finite bank. The best 8 collision losses get extra penalty and all pairs have exponential losses; repeated similar forms are costly. Geometry and English label assignment both change during search, not solely after generation. Corpus uses top 30,000 word types, available numeric and mixed data; synthesis weights numeric risk at 0.05 relative to prose, an unvalidated choice, mixed corpus used only for independent full audit. Adjacency overlap is a simplified visual proxy, not actual continuous reading. No density term. Visibility target and structural penalties are heuristic and no lexicographic human primary optimum is claimed.

## Iterations
93001: direct landmark graph construction, generic MST and cycle programs, optional rewrites. 100 rounds, 672 accepted geometry changes. Better than previous sequential construction but recurring open hooks and several weak dots.

93002: Boolean ellipses/rounded regions and arbitrary cutouts plus strong worst-pair objective. 140 rounds, 1225 accepted changes. Cutouts fragment shapes; strong internal score does not imply usability. Two glyphs failed sampled contour validity. Reject.

93003: related subtractive regions share parent coordinate frame; cuts cannot accidentally fragment existing parts. Additive disconnected components remain allowed. Stronger core-recognition and visibility loss. 170 rounds, 1264 accepted changes. Much reduced dominant-component confusions, strong optical proxy, but repeated open strokes, awkward silhouettes and an invalid exported contour in 6.

93004: independently weighted parametric strokes, deliberate anchors, curved or angular paths, CSG union, stronger orientation-normalized structure comparison. Two options per glyph per round, multichoice coupled block solution. Stopped at checkpoint 50/105 because the later motif experiment supersedes it; 388 accepted changes. Zero dominant-component errors but weaker optical and position-stress outcomes. No full lexical audit for this partial run.

93005: adds intrinsic skeletal path relation: geodesic diameter, chord distances of resampled landmarks with reversal invariance, endpoints, junction clusters, holes, stroke and distance distributions, rotation-normalized silhouette comparison. 95 rounds, 590 accepted geometry changes, last block 18 changes. Joint objective .26553 -> .03907; minimum pair score .02899 -> .18145, 10th percentile .09304 -> .23175. These numbers are within-run only; prior variants use different losses. Common latest observer on exported shapes is in `common_objective_pairs.json` and identifies several previous negative examples, but not a validated human similarity threshold. In particular 93003 remains competitive under that observer. The selected whole set still has visual recurrence (m/u/4, k/x, repeated open corners) and nonideal terminal geometry. No individual glyphs manually selected, edited or seeded.

## Export correction
Original 93005 raster-derived cubic fit produced one invalid-contour glyph and two native-raster topology mismatches. `export_geometry.py` instead exports the original planar union/difference geometry with adaptive cubic fitting or exact polygonal segments encoded as cubics. Original programs are unchanged. All 36 exact underlying planar topologies agree with delivered raster topology at the audit sampling scale, with one raw native raster discrepancy (l has a small sampling-induced apparent hole); no sampled contour self-intersection or boundary crossings. 2076 cubic segments, maximum coverage MAE .004496; not an analytic proof. Some segments are straight cubic approximations of previously sampled curves; future exact analytic union/export could improve compactness.

## Remaining blockers
Explicit whole-set similarity pressure works better than sequential placement, but the observer still permits recurring motifs. Better relational grouping and context recognition (common translation and flanker attribution) are needed. The active pair pressure could guide proposal allocation in addition to acceptance. No fixed family quotas, bans on detached segments or arbitrary aesthetic complexity limits. Position perturbation, partial occlusion and full component loss reveal limitations; complete component loss is diagnostic, not an automatic veto. Conventional fonts retain considerably more counters than these sets; a possible remaining generation/observer bias, not a quota target. No contiguous prose order in provided token corpus. No claim of learned reading throughput, accuracy, comprehension, comfort, density or global optimum.

## Independent exported-geometry diagnostics

All 666 exact-copy/blank regressions pass for every listed run. Aligned 3x3 scene classification: 0/108 errors at both blur scales for all. All margins and classification tests are proxies, not human reading performance. Components from separate raster thresholds may differ. Topology mismatch refers to native raster for old exporters and exact geometric topology for the corrected exporter.

| Candidate | Optical min sigma 2.5 | Dominant errors | Components | Multipart | Invalid glyphs | Topology mismatches | Offset 3x3 errors /108 each |
|---|---:|---:|---:|---:|---:|---:|---:|
| 92009 | 0.02128 | 17 | 64 | 24 | 0 | 0 | 12/19 |
| 93001 | 0.03184 | 5 | 42 | 5 | 0 | 0 | 3/8 |
| 93002 | 0.02387 | 15 | 55 | 15 | 2 | 0 | 7/5 |
| 93003 | 0.03217 | 2 | 41 | 6 | 1 | 0 | 3/5 |
| 93004 | 0.01575 | 0 | 39 | 2 | 0 | 0 | 7/10 |
| 93005 | 0.02093 | 1 | 38 | 3 | 1 | 2 | 5/6 |
| 93005_vector | 0.01980 | 1 | 38 | 3 | 0 | 0 | 5/6 |

93005_vector near-copy, scale and rotation tests: 0 errors each; position: 14; partial top/bottom: 5 each. Full component removal gives three negative cases. Independent nearest pairs k/x, i/6, n/9, i/l and e/t. Control optical minima at sigma 2.5: DejaVu .00472, Liberation .00379, Noto .00327. Controls have 0–1 dominant errors. A proxy optical advantage is not a claim of human superiority.
