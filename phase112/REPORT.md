# Phase 112 — Signed-region exchange development

## Decision

User requested new shape-generation algorithm using prior causal failures and the published ShapeComp rival audit. Replace fixed radial contour/gate construction with explicit vector filled-region state, signed topology surgery, exact native boundary gradients and simultaneous block proposals. This is solver development, not a perceptual observer or an alphabet. The two scientific gates remain blocked. Existing acceptance-v1 unchanged.

Prior causes: Phase89/90 persistent level-set design yielded noisy fragmented boundaries; Phase91 banks and prescribed graph operations repeated families; Phase109 fixed node/face capacity restricted access; Phase110 XOR and crossing penalty obstructed junctions; Phase111 Boolean still lost counters. ShapeComp approximation global r=.910 but exact nearest rival .530 in 36-shape groups, and upstream single-boundary fill may lose counters/components. These preclude optimizing one distance, proxy margin or average. Prior phases did attempt coupled search; novelty here is the free-boundary surgery and whole-set exact proposal transaction, not the idea of joint optimization itself.

## Algorithm

Represent all identities as independent geometric regions in a single coupled state, initially empty. Polygonal in current kernel, arbitrary continuous coordinates, multiple boundaries/components, no fixed vertex budget. A temporary native coverage tensor is the proposal subproblem, not persisted design state. For each block step:

- Obtain joint merit/active-tier derivative for all actual rivals and conditions from validated proposal observers, plus independent exact full-set merit/admissibility callbacks. Future calibrated multiclass posterior loss may aggregate all competitors via logsumexp of calibrated logits, not arbitrary ShapeComp-distance conversion. Keep per-observer, per-identity, natural-frequency/context and digit checks distinct; no unvalidated weighted score. Hard guards handle physical uncertainty, topology/feature survival, and no-sacrifice conditions; exact independent acceptance is not replaced.
- Finite projected trial in a bounded temporary native-area tensor. Equality at empty can give zero gradient, so use a deterministic seed to perturb a *joint contrast direction* across identities, not initial geometric seeds. Optimize the same joint proposal oracle with projected backtracking. Current numerical radius=.5 is development only.
- Interpolate signed trial changes on temporary jittered triangulations; cut triangles at signed utility levels and use exact vector union/difference to construct addition and removal regions. Evaluate whole-set block alternatives, not independently generated per-glyph candidates. Mesh and temporary tensor are discarded; vector coordinates are not snapped to a design grid. Exact scorer and admissibility can reject the whole block.
- Move existing vector vertices using actual native pixel-area derivative: for edge p->q, split parameter t at pixel boundaries, integrate per-cell derivative w times (q_y-p_y, -(q_x-p_x)) weighted by (1-t) for p and t for q. Orient exterior CCW and holes CW. Backtracking rejects invalid geometry and non-improving exact merit. At grid-coincident edges use symmetric weight; derivative is not globally smooth.
- Future adaptive line/cubic replacement and geometry hardening must use independent structural/native evidence; no intrinsic smoothness or simplicity reward. Advance and mapping jointly optimized only after full observer integration. Never stop merely at epsilon feasibility; use worst-confusion active sets with exhaustive audits, no sole nearest-rival shortcut.

Predeclared protocols SIGNED_REGION_PROTOCOL.md (7bb63fb), BLOCK_EXCHANGE_PROTOCOL.md (13a6597). Exact tested files and ZIP committed atomically 08b0bb6ccaf09be64c7623fc6ee915781cbeb4cb. Evidence signed-region-evidence.zip: 68855 bytes, SHA256 7fad48d911f2ce904c1ac03a2ec51df3b7e757027c42de33937889f3ab4107c7, Git blob d3922d4c27f476a957e1dea7c5a0ebefa9ecd30e. All original diagnostic WKT, vector outputs, traces, compression rows, code, environment and failures retained. Local Python 3.13.5, NumPy 2.3.5, SciPy 1.17.0, Shapely 2.1.2, one BLAS/OMP thread. No new dependencies, GH Actions or paid computation.

## Geometry-only recovery experiment

Only exact 15x29 native target coverage is passed to the solver; no target vector data or hand-made seeds. Compare eight original Phase111 target controls and four additional diagnostics (branch/satellite and cut ring). 8 outer iterations, up to 8 boundary steps each, 3 temporary mesh resolutions and 3 signed threshold alternatives. Actual shape IoU/topology evaluated only afterward.

| Seed | Target | Phase111 Boolean IoU | Signed exchange IoU | Output components / holes | Expected | Vertices |
|---|---|---:|---:|---|---|---:|
|111001|cross|.8225|.96769|1/0|1/0|187|
|111001|tee|.9671|.97629|1/0|1/0|201|
|111001|loop|.8066|.97893|3/1|1/1|238|
|111001|compact|.9780|.98880|1/0|1/0|130|
|111001|branch_satellite|—|.94960|5/0|2/0|218|
|111001|cut_ring|—|.97244|1/0|1/0|315|
|111011|cross|.9055|.95266|1/0|1/0|186|
|111011|tee|.9471|.96980|1/0|1/0|188|
|111011|loop|.7185|.97296|1/1|1/1|254|
|111011|compact|.9781|.98879|1/0|1/0|130|
|111011|branch_satellite|—|.96288|2/0|2/0|191|
|111011|cut_ring|—|.97276|1/0|1/0|309|

Matched eight mean IoU .890425 -> .974490. All twelve mean .971133; correct component/counter count 10/12. Both crosses connected, both loops have counters, one loop contains two excess components, one branch/satellite contains three excess components. All valid regions, all loss traces monotonic. Boundary-integral directional derivative oracle with hole and disconnected island absolute difference 4.62138e-9. Zero-loss idempotence and empty start passed. Local total fixture timing 10.43s including cross restart test. Timing and iteration budgets differ from Phase111; not a matched speed benchmark, not a reading or discrimination result.

Restart first attempt failed because checkpointing after early termination replayed an extra no-improvement trace record (exact same WKB/loss). Real interruption after first accepted outer step, then seven remaining steps, exactly matches uninterrupted WKB and trace. Production termination-state persistence, full joint restart and cross-runtime parity still needed. Record the failure; do not claim general restart certification.

## Joint transaction and clean-line diagnostic

Three tiny 5x5 algebraic oracle blocks (not glyphs; toy variance proposal, exact min-pair then mean squared-distance merit) had zero initial derivative. Coupled finite trial improved synthetic proposal 0 -> -4.16667, exact vector merit (0,0) -> (-11.92376,-13.58630). Every exact score call saw all three pairs, identical WKB on repeat, input unchanged, refusal guard prevented any move; primary regression rejected even if secondary improves. Toy scores are **not** proposed psychophysical objectives. Actual 36-way observer integration, context and full solver admission not implemented.

Native fitting alone still creates 130–315 vertices and can retain tiny fragments. Compression audit of all twelve previously fitted regions, topology-preserving simplification only, no selection:

| Chord tolerance (px) | Mean vertices | Mean IoU | Mean native squared error |
|---:|---:|---:|---:|
|0|212.25|.97113|.01404|
|.05|73.92|.96856|.02403|
|.1|40.17|.96399|.05480|
|.2|23.17|.95053|.20393|
|.4|13.92|.92697|.71491|
|.8|11.58|.87222|2.53250|

All twelve retained output topology under these simplifications, including the two wrong-topology cases. Do not choose a tolerance based on IoU or reward fewer vertices at expense of discriminability. Adaptive boundary partition, refitting and certified line/cubic replacement needed, including curved and topology-sensitive held-out families. Native raster fit underdetermines contours; optical/perceptual/structural constraints must resolve ambiguity.

## Next

1. Continue fresh original ShapeComp reproduction and independent human validation per Phase111, plus Watson-Ahumada and Freeman-Simoncelli. Never substitute synthetic toy score or pixel-fit objective as production recognition.
2. Improve exact topology surgery (small spurious regions, holes and cuts), adaptive native boundary refinement/line-cubic replacement and checkpoint termination; test held-out curved controls and native/export parity. Use independent structural observers for edit acceptance; do not erase useful detached marks with area rules.
3. Implement calibrated joint 36-way objective, mapping/common advance, all context rivals and robust feature survival; independently verify full solver gate and observer gate before alphabet synthesis. No alphabet or candidate promoted.
