# Phase 111 — recognizability and topology access

## Decision
The user rejected Phase 110's four abstract contour blocks as difficult to distinguish and lacking clean recognizable shapes, notably a basic cross. The previous 8,482 finite conditions established independent solver control-flow/feasibility, not good glyph design. Do not extend the same proposal objective to 36 glyphs. Observer and solver gates remain blocked. No alphabet synthesis.

## Causal code audit
Phase110 contour_solver.py (18a1e782) starts each gated contour from nine ordered radial vertices with rounded corners. A rectilinear cross requires twelve noncollinear corners; a two-region representation could construct it with fewer corners per region, but even-odd fill removes overlapping ink and the explicit 8*crossing_penalty discourages overlap. Thus unrestricted polygon syntax is not unrestricted *optimization access*. The original toy fixture stopped after 36 steps, rather than maximizing worst robust margin. Native finite conditions use EPS=1e-9 for positive separation; positive infinitesimal margins are not recognition quality. The arbitrary development area floor, absolute layout cues, and averaged proposal terms are not production fluency objectives.

## Controlled topology-access experiment
Protocol committed 8b43d50, source frozen before optimization at 5b98425. Seeds 111001 and 111011, four analytic target controls each, three arbitrary nine-vertex contours, identical latent initialization and 96 steps, exact native coverage after step24. Controls are diagnostic targets only, not glyphs, synthesis seeds, or a prescribed catalog. Compared original XOR + crossing penalty, XOR alone, and ordered learnable Boolean composition (each contour independently learnable add/subtract/closed, overlaps permitted). All 24 fitted geometries valid as native filled shapes; topology can still be wrong.

| Seed | Mode | Cross IoU | T IoU | Loop IoU | Compact IoU |
|---|---|---:|---:|---:|---:|
|111001|XOR + penalty|.6240|.4893|.3470|.8268|
|111001|XOR only|.6820|.9024|.8646|.9934|
|111001|Boolean|.8225|.9671|.8066|.9780|
|111011|XOR + penalty|.6127|.6184|.3842|.8034|
|111011|XOR only|.7792|.9634|.9591|.9749|
|111011|Boolean|.9055|.9471|.7185|.9781|

Two exact intersecting rectangles: union area63 and one component; XOR area54 and four components. Hole and cut reference operations pass. This analytic fixture verifies the algebra, not all differentiable/native Boolean paths. Without the intersection penalty, XOR crosses can fragment badly (11 components in seed111001). Boolean both crosses connected with no holes, T on seed111011 has three components, compact on that seed two; neither Boolean loop has a counter. XOR-only loop fits also have wrong topology. The high IoU can hide missing holes or tiny satellites; preserve all failures. More flexible composition is promising for junction access but not a sufficient generator. Need learnable addition *and* subtraction/contour birth access with exact native feature survival, no topology quotas. Target families use only two seeds; cannot generalize to arbitrary shapes. Approximately 16.1 seconds total fitting on CPU. No GH Actions.

## Positive recognition-distance audit
Predeclared POSITIVE_MARGIN_PROTOCOL.md (9e71190). For normalized rendered templates, signed distance to the decision hyperplane is dot(query,own-rival)/norm(own-rival). An exact fractional deletion adversary minimizes this distance at fixed position. This is a precise model of additive L2 perturbation, not a calibrated human observer. Projection oracle 80 random vectors, max error 2.776e-16; near-copy vs cross ordering correct in four centered conditions; exact ties zero. Two scales, two blur widths, fractions 0/.025/.1; one offset, original placement and separately centered 55-area shapes. Archived Phase110 four exact geometry verified against contour-four-evidence.zip, native JSON SHA256 65376e2e22c520aa606abf9048fc58e38f04e612244e193505b7b0a1ee5e2ff9. Worst across all directed pairs/render conditions:

| Bank | Physical worst at 2.5% deletion | Centered equal-area worst |
|---|---:|---:|
|Rejected Phase110 four|2.24288|.69804|
|Analytic controls 111001|.97274|.62065|
|Analytic controls 111011|.92083|.87426|

Physical margin favors the visually rejected four blocks; centered margin does not consistently prefer the analytic controls. The control sets are not optimized alphabets, matched structural difficulty, or human ground truth. This is evidence that a single pixel-energy/template margin cannot resolve the user-observed problem, not evidence that the four are better. Do not select or optimize solely by this metric, nor fit a new threshold to these controls. Keep structural whole/core/opened, attachment, robust optical/context and lexical evidence separate. A new positive objective must reward *robust distinguishing structure* (coherent articulated lines, junctions, enclosed/open regions, relational configuration when informative) without requiring particular topologies or rewarding extra complexity. Test under independent feature perturbation and held-out human-relevant shape controls, including clean crosses and near-identical blob controls. Preserve conventional reference performance and fluency-first objective. No invented noise calibration. Position envelope and exhaustive context not evaluated in this audit.

## Reproduction
Exact source `topology_access.py`, `positive_margin.py`; archive `development-evidence.zip` SHA256 d95ac077ca124db490adc375890636b55b341207dc699221cb2ee2e3ab5cbd66 contains all six raw target/fitted WKT and results, full directed margin arrays, source, environment/commands and diagnostic render. Python scientific environment from Phase110; run with PYTHONPATH=phase110:phase100:phase106:phase107 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1. No new production thresholds, no synthesis or acceptance promotion. Next prioritize topology/recognizability research rather than another expensive audit of irrelevant candidate geometry.
