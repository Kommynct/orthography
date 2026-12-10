# Canonical-skeleton experiment — GitHub-only handoff

## Latest priority and visualization repair (2026-12-10)

The historical `t` first-acceptable result exposed an optimizer failure: round-robin selection from top proxy scores spent little time on `m/0`, ignored visually flagged `c/7` because its score was below 0.74, and accepted the first easy collision-excess gain. A first best-of-batch implementation erroneously preferred a `c/7` review-only improvement over a substantial `m/0` collision reduction. That ranking bug is fixed and regression-tested.

- `config.json` explicitly tracks reviewed risks `["m0","c7"]` **separately** from thresholded machine collisions. Their actual numeric scores are never changed, reweighted or relabeled to fake a machine collision. Review-only edits can pass if the focused score improves by at least 0.005 and no collision excess or reviewed risk worsens.
- `engine.priority_pairs` and `plan_pair_trials` select the prioritized conflicts and try both eligible glyphs, rather than round-robin first-acceptable edits. `engine.candidate_rank` compares all valid bounded proposals and ranks by fewer flagged collisions, then greater global collision-excess reduction, then focused improvement.
- `canonical_skeleton_masks` is now the **shared exact scorer and renderer source**. Every smoke/optimization publishes `canonical_skeletons.png` (all 36 glyphs at blur 0/1.2/3.5), `canonical_focus_before.png` and `canonical_focus_after.png` (enlarged `m/0` and `c/7`). These are 64x64 centered binary centerlines **before** rotation/reflection/scaling and skeleton softness. A regression test checks that the display derives from the same masks as the numeric descriptor. **Show these images inline with every substantive iteration/result** so the owner can inspect actual skeleton structural progress, not just the stylistic SVG.
- Successful validation: `smoke-pairqueue-fix-20261210-01` (Actions 48650315878); `smoke-rankglobal-20261210-01` (Actions 48650809928); `smoke-canonical-images-20261210-01` (Actions 48651085808).
- Focused optimization `opt-rankglobal-skeletons-20261210-01` (Actions 48651337941), source `c904d1dfdf5eaa31630bf881c24988d92e50db08`, evidence commit `8ed8c1c4be8dea18290dff7247f503179d38c95e`: selected `m`. `m/0` 0.877869 -> 0.828302; global collision excess 0.0471269 -> 0.0359162 (23.8% reduction); nine flagged pairs persist. Preserved fill, counter and topology; shifted existing left outer boundary from x26 toward x50.
- Next focused optimization `opt-focus-c7-skeletons-20261210-01` (Actions 48651590318), resumed from the preceding candidate, source `8ed8c1c4be8dea18290dff7247f503179d38c95e`, evidence commit `4534debf9772276022d2c4f523911376d10fb9b3`: selected `c`. `c/7` 0.692518 -> 0.639271 without worsening `m/0` or global collision excess; still nine flagged pairs. Changed existing left projection from x26 toward x50.36. `c/7` remains a human-flagged risk, **not** a thresholded machine collision; status `review_only_improvement`.
- Both edits mainly shift preexisting boundary extents and do **not** establish fundamentally different skeletal topology. Treat as provisional numerical reductions only. Next algorithm work should compare skeleton connectivity, branching, distinctive features and human confusability rather than merely score local boundary shifts. Do not loosen existing source/counter/collision gates, change research reserves or claim superiority.

**Current provisional candidate:** `results/cloud/runs/opt-focus-c7-skeletons-20261210-01/candidate.svg`. Inspect `canonical_skeletons.png`, `canonical_focus_before.png`, `canonical_focus_after.png`, `chart.png`, native-size specimens and `report.json` before using it as a resume source. Source for any new request must be **the current exact HEAD after this handoff edit**, not an old evidence SHA. Every run remains opt-in through its own request-only commit.

Updated 2026-12-10. Repository `Kommynct/orthography`, branch `experiment/canonical-skeleton-local-v1` (public). This is an isolated, separately authorized experiment. **No research qualification, accepted inventory or production font was changed.** Main Phase186 observer stop remains active. No owner desktop, paid or private-runner compute, schedules, automatic retries, reserve access or `main` edits.

## Verified execution and reproducibility

- Standard public GitHub Actions `ubuntu-24.04` only: `.github/workflows/canonical-skeleton.yml`. Push of a **separate, request-only** `experiments/canonical-skeleton/run-request.json` commit with `[skeleton-run]` triggers one bounded job; normal code/docs commits do not.
- `source_commit` must match exact HEAD before the request; unique id, seed, target or null, max_evals <= 8, max_changes <= 2, resume_from null or reviewed committed candidate. No owner runner or automatic retry.
- `cloud_runner.py` publishes `results/cloud/runs/ID/{summary.json,report.json,manifest.json,all_pairs.json,candidate.svg,chart.svg,chart.png,native_*.png}`; nonzero exit on a partial result is expected. Manifest has source tree, hashes, runtime and output checksums. Keep the report and every rejection.
- Baseline: `baseline/T021_G6_approved_123.svg.gz`, provenance locked; only authorized digits 1/2/3 were changed from T021-G6 and they remain locked. 36 glyphs, all 630 pairs and native 14/18/24px phases.

## What failed and what changed

The first actual run `opt-20261210-01` accepted a broken `i` by converting its original filled contour to a malformed six-segment stroke. Its apparent 9->7 collision reduction is **invalid as a design improvement**; never resume from that candidate. Subsequent fitting/cropping fixes alone were insufficient because reconstructing filled shapes from raster medial skeletons destroys essential contours.

Active `engine.run` now uses `vector_proposals.py`: edit original native SVG path contours in place, never convert fills to strokes, never add motif templates or copy Latin. Deterministic single-feature moves either shorten a preexisting contour extremity along one axis or adjust an existing arc/curve. `synthesize` and graph-fitting helpers are legacy diagnostic/test code, not used by the optimizer.

Hard checks are: identical source primitive/fill/stroke attributes and subpath counts; same components/counters at two rendering sizes; direct unaligned overlap >= 0.90 against source **and baseline**; native pixel ink change <= 0.25 for each phase; no additional clipped ink; preserved digit locks and identity/case definitions. Full-inventory structural/native collision checks reject new collisions, worsened existing flagged collisions, and any worst-pair increase, using raw (unrounded) scores. All thresholds are development safeguards, **not human-reading laws**.

Two bounded tests demonstrated limits: `opt-contours-20261210-01` (broad warp, 0 accepted; excessive silhouette changes) and `opt-local-curves-20261210-01` (isolated curve changes, 0 accepted; mostly score-insensitive). Both have complete negative evidence.

## Latest verified provisional result

- Latest test: `smoke-extremity-20261210-01`, successful Actions run `48648635887`.
- Source commit of the verified provisional run: `8623ae5cc0da2495f4b6f411aa9f448846f9c24a` (for the **next** request, resolve the new exact branch HEAD before committing).
- Request commit: `c21566a1fe3b63e55c1032363c319660ed3a94e2`, run `48648839208`, result `opt-extremity-20261210-01`, archived at evidence commit `06bf6830e9c45ed34a6a6811859b21f2a88bd215`.
- One accepted edit to **t** only: existing left crossbar endpoint x=50 shortened to ~74.30, same filled path/contour topology. Source overlap 0.968689, worst native relative ink change 0.0337063.
- Nine to **eight** flagged collisions. `a/t` 0.788501 -> 0.732771 (unflagged); `t/1` 0.790078 -> 0.780618 (still flagged); collision excess 0.0471269 -> 0.0439166. Worst `i/z` stays 0.881445, `m/0` 0.877869. No reported new/worsening flagged pairs.
- The run rejected an `i` edit despite improving `i/z` because it introduced `b/i` and worsened `i/r`; it rejected an `m` edit that worsened `m/0`. Full reasons in `report.json`.
- **Human validated: false.** This is a provisional structural proxy improvement only, not a completed alphabet or demonstrated advantage over Latin.

## Next decision

Inspect the actual candidate's `t` geometry and 36-label chart/native specimens before choosing `resume_from: "opt-extremity-20261210-01"`. Avoid treating an 8-collision inventory as acceptable. Priority remains worst `i/z`, `m/0` and other remaining flagged pairs. The current conservative single-feature engine cannot perform coherent nonlocal topology creation or reversible multi-glyph transactions, and the proxy lacks independent trained-human wrong-identity, word-level crowding, speed/comprehension and comfort validation. Do not lower gates to create artificial progress. Future runs must be individually requested with new IDs and exact HEAD, not automatic continuations. Main Phase186 research qualification and its independent reserves remain frozen.

Read `AGENTS.md`, `PROJECT_STATE.md`, `docs/CONTRACT.md` for standing main-project restrictions, then this file, `config.json`, latest `summary.json`/`manifest.json`, and selected implementation or visual evidence only. Keep connector calls and model-token usage small.
