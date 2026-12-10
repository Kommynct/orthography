# Canonical-skeleton experiment — GitHub-only handoff

Updated 2026-12-10. Repo `Kommynct/orthography`, public branch `experiment/canonical-skeleton-local-v1`. This is an isolated, separately authorized development experiment. **No research admission, main-branch edits, independent-reserve access, new accepted glyph inventory or production font.** Phase186 human-observer qualification remains blocked. No user desktop, paid/private runner, background jobs or automatic retries.

## Latest: observer-scale skeleton minimization

**Problem:** 112px grayscale -> blur 0/1.2/3.5 -> binary/crop/enlarge -> medial thinning preserved style-specific subpixel bends. Example: the tiny hook at upper left of `u`. Thinning alone is not morphological/style simplification, and early binarization creates pixel-grid features.

**Current implementation**:
- `engine.py` contains `legacy_canonical_skeleton_masks` strictly for diagnostic comparison; active `observer_skeleton_stages` filters at 14/18/24px-equivalent physical reading sizes, operating on a high-res 112px grayscale field to avoid low-res aliasing. Grayscale is cropped/normalized then thresholded. Every centerline is extracted in D4-canonical orientation to avoid mirror/rotation thinning bias.
- New `skeleton_geometry.py` traces degree-two paths, prunes short endpoint-to-junction twigs only under topology preservation, straightens already nearly-linear strokes, smooths broadly curved strokes rather than flattening their bowls, and may align a short terminal flourish to its principal axis under viewer-size displacement/run limits. All explicit parameters in `config.json`; do not tune to force a single desired glyph.
- `engine.canonical_skeleton_masks` is the **same code path the structural scorer uses**. Comparison retains separate 14/18/24px native raster checks, all 630 pairs, reflection/rotation/scale and small translation tolerance. These proxies are **not validated human recognition**.
- `cloud_runner.py` publishes labeled `canonical_skeletons.png` (all 36, three reading sizes), `canonical_focus_before/after.png` (m/0 and c/7), `u_skeleton_stages.png` (old thinning, native optical thinning, final simplification) and `skeleton_diagnostics.json` (pixel counts/topology), plus original SVG chart, candidate and native specimens. **Show actual minimized skeleton image with each relevant result**.

**Verified latest smoke:** `smoke-terminal-axis-fix-20261210-01`, Actions run `48656418083`, successful with **76 tests** and no glyph optimization. Immutable evidence commit `81fadf7eb7232eaf4b425912a206165260c1c4e7`. The 14px `u` top-left terminal is nearly straight and its lower bowl remains rounded; 18px/24px still retain some upper kink. All tested connected components/counters and known wrong-collision fixtures survived. **Do not claim fully style-free skeletonization.** New observer reports 33 flagged pairs at the unchanged threshold; the old 9-count came from a different descriptor and must NOT be compared as progress or regression.

Exact visual evidence:
- `results/cloud/runs/smoke-terminal-axis-fix-20261210-01/u_skeleton_stages.png`
- `results/cloud/runs/smoke-terminal-axis-fix-20261210-01/canonical_skeletons.png`
- `results/cloud/runs/smoke-terminal-axis-fix-20261210-01/summary.json`, `manifest.json`, `skeleton_diagnostics.json`

**Limit:** the top-left `u` shape is partly several pixels across at 24px reading height. Optical filtering alone cannot classify a coherent surviving hook as *style* rather than a distinguishing feature. Any further removal requires a properly tested style-invariant structural abstraction across alternate renderings or human-calibrated visibility/confusability, **not** a special-case `u` patch or indiscriminately larger blur. Independent human wrong-identity prediction remains unqualified. Preserve frozen research controls.

## Earlier source-preserving contour optimizer

- The first actual `opt-20261210-01` stroke reconstruction corrupted `i`; NEVER resume it. `engine.run` now edits the original native filled SVG contours in `vector_proposals.py` only; `synthesize` is legacy diagnostic code. Enforce unchanged fill/stroke/subpaths, components/counters, direct silhouette overlap >=0.90, per-size native ink changes <=0.25, no added clipped ink, 1/2/3 locks, all 630 full-inventory checks. Run requests always explicit and bounded.
- Previous source-preserving provisional optimization `opt-rankglobal-skeletons-20261210-01`, evidence `8ed8c1c4be8dea18290dff7247f503179d38c95e`, changed `m` (m/0 0.877869->0.828302 under **old** proxy). Followup `opt-focus-c7-skeletons-20261210-01`, evidence `4534debf9772276022d2c4f523911376d10fb9b3`, changed `c` (c/7 0.692518->0.639271 under old proxy) without worsening m/0. Both are **unqualified, style-specific provisional SVG edits**. Do not compare these scores against the newly modified observer; rerun audit from candidate if explicitly authorized.
- `priority_pairs` explicitly considers owner-reviewed m/0 and c/7 risks separately from numerically thresholded collisions; does not falsify scores. Global collision count/excess ranks best-of-batch before review-only gains.

## GitHub-only execution rules

- Workflow `.github/workflows/canonical-skeleton.yml` uses standard public `ubuntu-24.04` 9-minute CPU Action, pinned dependencies, no paid compute. Only request-only commits touching `experiments/canonical-skeleton/run-request.json` with message containing `[skeleton-run]` can dispatch. Request includes unique ID, exact `source_commit` equal to previous HEAD, max_evals <=8, max_changes <=2, seed, target or null, resume_from or null. Smoke has zero eval/change. No automatic retry.
- Every job archives immutable JSON/PNG/SVG and checksum manifest, including failures/partial changes; nonzero optimize exit can still archive evidence. Change code/test/docs only on isolated branch, never run on owner machine.
- To resume: read `AGENTS.md`, `PROJECT_STATE.md`, `docs/CONTRACT.md` and focused experiment README/engine/config/tests/latest immutable report, then inspect **actual** 36-glyph and `u` skeletons. No more edits should be made solely to increase proxy score without evidence it predicts human reading. Each future request requires a fresh exact branch HEAD, not one of the previous evidence SHAs.
