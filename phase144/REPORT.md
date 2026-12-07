# Phase144 — integrated evidence representation and transaction shadow

No new dataset acquisition; no new human experiment. Phase119 and acceptance-v1 unchanged. All admission gates remain blocked/pending as before. This is an actual implementation/falsification phase, not another acquisition. No alphabet or qualified observer. Python NumPy 2.3.5, SciPy 1.17.0, Shapely 2.1.2, scikit-image 0.26.0, prior Pillow. No new dependencies or Actions.

## Implementation

Automatic multiscale region proposals: exact-positive-coverage support, distance-transform h-maxima and watershed at .45/1.1/2.2 native units, disconnected regions retained, continuous contrast-weighted area, centroid, covariance, signed third moments and axial gradient features. Absolute mass not normalized to remaining query ink. Per-part signed spatial relation fields to other parts, using absolute mass. Exclusive Hungarian matching with optional zero-credit unmatched terms; credits capped by minimum visible mass. Bounded rival-dependent template weights .25..1. These are provisional engineering hypotheses, not calibrated salience. V0 conditioned assignment optimized weighted template credit rather than total query+template credit; V1 corrects objective to (1+w)*credit and fixes zero-query conditioned missing-template discontinuity. H-maxima partitions still have topology/threshold discontinuities, and 7/8 exemplar shapes have just one region at coarsest prominence. This does not infer distinctive contour parts.

Added continuous boundary support: Gaussian gradient-mass measure, bilinear partition of unity into 4/8-native-unit support cells, actual signed/axial orientation and positions, relation evidence. Grid is quadrature, not glyph constraint. Discard only <1e-12 numerical mass and assert retained mass parity within 1e-9. Optional capacity-constrained max-credit linear program (HiGHS), row and column capacities, unmatched explicit; split flow is allowed without multiplying evidence. No fixed family or hard .5 contrast threshold. Local and relational residuals separate. Exact LP cost around 19ms per two-level local+relational comparison on sampled pair; needs caching or certified screening before full-count.

## Retrospective human choice

Reused exact exposed Phase142 baseline cache, training/calibration indices and eight response alternatives. Source normalization 20 native units max span in 24x24 canvas, 4x coverage supersampling, fixed orientation; task-specific, not allowed to rescale optimized glyphs independently. Same eight-way likelihood with uniform lapse, nonnegative coefficients, ridge 1/12; gradient and convergence checks all pass. V0 10 fits, V1 14 fits. All original held outcomes already exposed; no new blind validation claimed.

| Model | calibration NLL | exposed reader-only | exposed held-any family | exposed both-family |
|---|---:|---:|---:|---:|
| Native | 1.972640 | 1.685350 | 2.072070 | 2.226373 |
| Phase142 structure | 1.844084 | 1.554923 | 1.739616 | 1.767284 |
| Region exclusive | 1.777699 | 1.447264 | 1.909673 | 2.158131 |
| Region relational | 1.778829 | 1.410112 | 2.026339 | 2.388911 |
| Region conditioned (cal-selected) | 1.773704 | 1.414458 | 2.056783 | 2.438053 |
| Boundary transport | 1.824417 | 1.510853 | 1.800458 | 1.894347 |
| Boundary relational | 1.843450 | 1.477798 | 1.876339 | 2.044075 |

V0 similar: conditioned held-any 2.056872, correction does not solve transfer. On distinctive swap donor mass V0 conditioned .141662 vs .489744 human, structural .165999. Correct automatic extraction alone insufficient. Do not optimize these fitted scores into 36 glyphs.

## Physical and contextual diagnostics

Exact coverage operation reproduced from Phase132 Canvas, no prior rejected glyph seeds. Uniform half fade halves area and boundary mass to numerical precision. Identity residuals zero; conditioned blank-limit check passes. Fresh two-component vs one-component fixture: region half-fade margin ~4.6e-10 / 1.9e-11 at 2x/4x; boundary local +.090365/+ .092601, boundary relation +.082853/+ .084883. At .25 contrast both negative. This is new engineering fixture, not replay of Phase135 witness or human correctness. Symmetric missing-template cost is a concrete failure mode; separate query-explained and missing-template evidence in contextual module rather than assuming equal human penalties.

Whole three-cell transport computes full query and full candidate sequence jointly, capacities prevent duplicated ownership. Returns query unexplained, template missing, unmatched and cross-cell credited mass; centroid-cell attribution only a summary, not a latent human ownership posterior. At 2.5 native-pixel component shift, crop relational margin .003906/.015688 (2x/4x) vs joint total relational margin .523020/.537989 (different units; compare sign/near-zero within respective residual families, not magnitude as performance). At 4 pixels crop negative and full sequence negative -.095473/-.082243; residual ownership unresolved. No actual trigram population or human sequence fit.

Whole-state SetRisk.evaluate compares every target/rival incl blank, intact/fade/blur/shift, each channel separate, recomputes set weights after complete block, caches only set-independent distances. Shadow test five fresh control geometries, 100 named rows per resolution, actual signed merge, new hole cut and growth. 2x wrong rows before [7,8,10,6,13,4], after [7,13,13,7,12,7] (native, region local, region relational, boundary local, boundary relational, region conditioned); 4x before [7,10,11,4,13,6], after [7,14,14,4,12,9]. No edit accepted, no gate promotion. bridge.py connects existing Direct.patches and Parameterization.curves/curve_regions.region by caller-provided objects, screens two adaptive tolerances; package import/identity smoke passed, actual existing solver invocation and free cubic move not yet executed. Do not claim integrated optimizer, full-count synthesis or exact continuous topology certification.

## Independent source metadata only

Already supplied 1shot_2020.zip, SHA256 2e292e8d20eadc7a550c1788d058797832f00e1a6f3dc87582221627d1dcb1f3. All 10,000 filenames uniquely map class/context/bin/shape to 40 actual MAT arrays, 500 readers exactly 20 classes each, 5000 each one and 16 samples. All 95,000 contours finite 101x2 with identical first/last endpoints and span 1. Filename index verified with obj_id, contxt_id, dist_id; stim_num matches shape index only 500/10000, do NOT use it as shape index. Use author helper and actual filename. Raw response struct parsed but no outcome values scored or fitted; independent reserve remains untouched. License/actual image rendering semantics and fit/split protocol must be verified before use. Do not request it again.

## Reproduction and artifacts

Source modules transferred as text; exact executed versions, both frozen fits, full retrospective metrics, geometry/sequence controls and reserve audit in conversation evidence.tar.xz (16436 bytes, SHA256 a4b93d9354af6af7fe45dd06394abfc89feba5674b1013457961df924159750f, git blob expected 9aa170d681b50bba42e460ca7204a0fd4982d810, full archive not transferred). Source modules include import-only package adaptation, smoke tested. Executed source hashes observer 7365a653321263cb8d90e4c99ac25bb6e701432b6777069c5e1835a98a86b75f, boundary 74ade881d95d71ca32f9833d787388d54fdfdeb90340e5a88489dd31ad563b98, fit 2a5e10793ef0bcbf08ded97e967e2c1cb8d256b6a8a153682ecc48eacf0278d6. Exact frozen v1 SHA256 3cc789d7475247b7f078ec48ff9e88b64fb455ed86e0b53a82d36b06e1ca0ee6, retrospective cb68f5f0c9ec48b9c2cba2193642a66affc7194e4040bb94889e7391b22b5c6b, controls 78c860aefaf620b0257eacb836a312e589c23695aeb7f4eb91d0ddaa8bc23c3d, sequence controls 44020906857adbc8be2bad9a68596d34bd6097ec649bf9139539e0e540fdfa9c. Full raw human rows not redistributed. Recreate Phase142 cache using extracted phase142/evidence.tar.xz readout.py and original archive, then:
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase144/fit.py /path/One_shot_drawing_task.zip /path/shape_cache.npz
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase144/geometry_controls.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase144/sequence.py
    python phase144/reserve_audit.py /path/1shot_2020.zip

## Next implementation

No additional dataset search, no isolated salience regression or more arbitrary distance tuning. Use actual query/expected-template evidence separately, infer visibility and assignment uncertainty conditional on whole sequence and actual alternatives. Match identities jointly using geometry-conditioned exclusive capacity and actual contextual rival set; preserve absolute contrast and physically relevant orientation. Fit constrained choice likelihood with existing development evidence; validate a materially improved implementation against the untouched 1shot source with reader/family splits, not by repeatedly tuning exposed Phase142. Need source-disjoint learned/crowded readout evidence before observer admission. In parallel wire and execute actual Phase135 signed transaction proposals and Phase118 free cubic motion with shadow/independent safeguards. Correct visible shape/topology and computational failures rather than maximizing synthetic margins; proceed only to bounded nonqualifying fresh 36-way diagnostics when proposal is materially supported. No old seeds, no fixed shape families, no qualification or acceptance-v1 changes.
