# Phase142 — novel contour identification and crowded appearance: partial transfer, insufficient specificity

Both Phase141 archives supplied and verified; do not request again. Tiedemann et al., eLife 11:e75485, DOI 10.7554/eLife.75485; data Zenodo 5230306, CC BY 4.0, 177584538 bytes, MD5 49cf0720b300724eb87a53ee7d6646dd matches published. Gomes Tomaz et al., Vision Research 247:108873, DOI 10.1016/j.visres.2026.108873 (online July 6, issue October 2026), OSF kvdxt supplied 1580845 bytes, data-specific redistribution license unverified. Do not redistribute raw response rows. Archive SHA256s in PROTOCOL.md. Installed NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3, Pillow 12.3.0, openpyxl 3.1.5. No new dependencies or Actions.

Protocol committed f584a71 before fitting; schema amendment 1b0b0eb. Exact source and coefficient hashes frozen at 545bbbdb3b7f8d4caa7da18785d43d5b0c52ddd3 before held scoring; archive exact executed source + frozen fits + aggregate evaluation now committed as evidence.tar.xz, 12368 bytes, SHA256 029470150fae827efad0717813adad499decd29394f9302f35970847583cc34c, verified Git blob 5da00788a8ecbc39d19dbb244afbac89bdcefae1. No raw source participant rows included. Evaluation outcomes now exposed, no blind reuse.

## Eight-category swapped contour judgments

All 560 geometry records and 8400 choices verified by duplicate reader tables, 8x7x2x5 factorial, 15 readers. Actual original archive shape-1 exemplars per readme; 5 swap records have trailing NaN padding (506,517,526,547,550), removed only verified padding, 10 multi-index source fields retained without interpretation. Contours are archived coordinate geometry, not exact displayed bitmap; normalizing bounding box max span and rasterizing to 128x128 are explicit task-specific approximations. No assumed physical viewing scale. Exp5 annotated contours and 299 segment scores use own coordinates, not assumed aligned to Exp1. 320 contours, 40 per family. All models see eight exemplar geometries as actual response alternatives. Fixed DEV 1,3,5,7, CAL 2,6, HOLD 4,8; 9/3/3 reader split. Train 120 shapes x9 choices, calibration 180x3. Held at least one source/donor 260x3; both held 20x3 subset; reader-only 120x3 disjoint from held-any. Published qualitative result known. No imp_swap, base or donor metadata fed into prediction. Annotation learned on DEV only; cache computed labels/features for other families but fit uses DEV mask. No use of old glyph seeds.

Structural feature channels: signed contour turning and axial orientation at 1/3/8 of 96 arc samples, soft relative spatial radial/angular histograms; nearest feature correspondence in both directions. Fixed eight-rival contour relevance from nearest relative feature distances; regression of actual developmental annotation scores on curvature and nearest rival summaries, weights .25+.75 clipped predicted score, candidate-template-conditioned (no query true identity). Unweighted and weighted have same choice parameter counts, positive coefficients, uniform lapse (all six fits converge, analytic finite difference check <1e-4, normalized). No one-to-one/global coherent correspondence or grouping model yet. Neither geometry normalization nor any fitted weight is a general visibility model. Native aligned raster, unweighted structure and conditioned models ridge 12 selected; calibration NLL 1.9726396 / 1.8440836 / 1.8369678.

| Reserved split | n | native | structure | conditioned |
|---|---:|---:|---:|---:|
| reader-only | 360 | 1.685350 | 1.554923 | 1.553871 |
| held reader + any held family | 780 | 2.072070 | 1.739616 | 1.762238 |
| both source and donor held (subset) | 60 | 2.226373 | 1.767284 | 1.801123 |
| held distinct part swapped | 390 | 2.076593 | 1.806966 | 1.830426 |
| held indistinct part swapped | 390 | 2.067546 | 1.672265 | 1.694051 |

Uniform NLL ln(8)=2.079442. Structural gains vs native for all three reserved readers, held-any 16.0% NLL reduction, both-held 20.6% (small subset). Conditioned worse than structure on all three held-any readers. Human donor-choice rate on distinct swaps .489744 vs native .137172 / structure .165999 / conditioned .164120; origin on indistinct .764103 vs .159260 / .258436 / .253815. Both-held origin+donor mass observed .95 vs native .240467 / structure .353977 / conditioned .339321. Therefore not close to adequate identity likelihood. Top-choice agreement held-any native .18718, structure .37821, conditioned .36923; not recognition accuracy because outcome is human category judgment, not objectively correct donor or source. Held Exp5 annotation RMSE constant / intrinsic / conditioned cat4 .281192/.264020/.265206; cat8 .337620/.295074/.281622. Some evidence feature relevance predictable but not sufficient for category transfer. No admission.

## Appearance reports

kvdxt has two 1160x54 tables differ only 14 HumanSimilarity entries; use v2; 29 readers x40, 600 healthy-control responses only. Paper methods foveal 500ms, individually sized 1/1.5 MAR squares, 5x5 central letter and four bars on 9x9 lattice, response made binocularly. Exact response IDs agree with non-unselected code records all 1160. Sentinel ID81 always unselected, excluded (all 0..80 complete). Known physical silhouette constrains indexing but six sign-pair ambiguities remain; all 64 plausible mappings match all ten stimulus masks exactly. Average spatial features over mappings, not true latent path likelihood; raw target/response index comparison valid, precise location unknown. Gray code values recorded but physical intensity encoding not validated; use selection only, report aggregate code histogram, not visual contrast calibration. Baseline marginal Bernoulli selection uses target/flanker/central and other blanks, size, eye, crowding, radial position and condition interactions. Local adds neighbor axial/diagonal counts, distances and interaction features, same regularized logistic fit (not joint full-pattern likelihood). Control reader split 9/3/3, held L/T; train 216, cal 72, eval reader-only 72, held letters 48. Local selected calibration .503089 vs baseline .507408.

| Reserved split | baseline NLL per square | local |
|---|---:|---:|
| reader-only | .438955 | .439476 |
| reader + held letters | .426816 | .428153 |

Held-letter Brier .136590 vs .137873; model misses central blank intrusion and target loss. In held flanked trials target selection .430556 observed vs .532817/.527995; central blank .179688 vs .310541/.336288; other blank .277778 vs .199833/.193866. Isolated other blank .013393 vs .116096/.112587. No marginal appearance validation, and no calibrated grayscale survival or ownership likelihood. Pixel values correlate within reports; do not treat 9720 held square outcomes as independent observations. No combined glyph loss.

## Reproduce

Extract evidence.tar.xz into empty working directory, use original two supplied archives, retain committed frozen coefficients. Reproduce fit to new files and evaluate original frozen models:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python readout.py /path/One_shot_drawing_task.zip shape_cache.npz fit new_shape_frozen.json
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python readout.py /path/One_shot_drawing_task.zip shape_cache.npz eval new_shape_evaluation.json shape_frozen.json
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python appearance.py /path/kvdxt-osfstorage-archive.zip fit new_appearance_frozen.json
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python appearance.py /path/kvdxt-osfstorage-archive.zip eval new_appearance_evaluation.json appearance_frozen.json

Full source hashes in FROZEN.md; exact evaluation hashes shape 54e8108db36fa5a6e899a2c6dd4468f306882c72d19ed4d271b2f5e624bc6029; appearance 449456fedc22f63246a3ff023d37c1a4ac2fb53c9b2479d7778964c3407c298a. No independent full clean checkout replay.

## Next concrete experiment

Reuse source Exp4 corresponding-parts experiment (actual independent human marked correspondences) and Exp2/3 actual membership responses; inspect precise coordinate/semantic links, avoid leakage from shared source drawings and already exposed Exp6 validation. Use correspondence likelihood to learn coherent parts/relations, not global scalar salience or hard nearest points. New data not requested before inspecting this acquired evidence. Prior Phase139 contrast relational retention remains auxiliary; Phase140 custom participation remains deferred. Keep Phase137 continuous contrast, separate immutable hard safeguards, Phase119 coupled continuous geometry design and acceptance-v1 unchanged. No new alphabet or solver/observer admission.
