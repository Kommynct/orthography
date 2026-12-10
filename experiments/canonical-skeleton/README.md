# Experimental canonical-skeleton orthography engine

**Current operation: GitHub-only.** Use the public repository's experiment-branch Actions workflow through ChatGPT + the GitHub connector. The historical NixOS/local instructions below document a fallback implementation; **they are not required and must not be assigned to the owner**. No paid runners, desktop execution, scheduled retries, or changes to research qualification.


**Isolation:** This experiment does not modify or qualify the accepted `Kommynct/orthography` research inventory. The research `AGENTS.md`, `PROJECT_STATE.md`, `docs/CONTRACT.md`, `ci/research_state.json`, `ci/protocols/acceptance-v1.json`, reserves, and negative fixtures remain authoritative for the main project. The owner separately authorized *this isolated branch* to develop generator code without lifting the main Phase186 stop.

## Verified source

- `baseline/T021_G6_original.svg.gz`: exact SVG from the originally attached `T021_O10_circular_contour_study(1).zip`, `T021_G6.svg`.
- `baseline/T021_G6_approved_123.svg.gz`: same 36 stored identity groups and 26 uppercase definitions; **only** digit `1` (large open bottom circle), `2` (large open top/bottom circles) and `3` (three separate curved bands) changed.
- `baseline/provenance.json`: source and assembled SHA-256 values, exact origins of the three exceptions.
- A `.svg.gz` file is an ordinary gzipped SVG; decompress to inspect or edit.

Do not silently substitute anything from T024 through T032. The T021 baseline is not a qualified or approved final alphabet. Its original identity mappings (including `data-storage-key`) remain as supplied.

## Run locally (NixOS)

Use the existing pinned repository development shell; it already includes Python, NumPy, SciPy, scikit-image, Pillow, CairoSVG, and Git. No pip or system-wide package installation.

```sh
nix develop --command python experiments/canonical-skeleton/engine.py verify
nix develop --command python -m unittest discover -s experiments/canonical-skeleton -p 'test_engine.py' -q
nix develop --command python experiments/canonical-skeleton/engine.py audit --out .ci-work/skeleton-audit
nix develop --command python experiments/canonical-skeleton/engine.py run --target w --seed 1 --max-evals 100 --max-changes 1 --out .ci-work/skeleton-run
```

`run` returns 0 only on passing *provisional proxy screening*. An incomplete result returns 3; configuration, source or geometry errors return 2. A partial improvement still writes `.ci-work/skeleton-run/provisional.svg` and `.ci-work/skeleton-run/report.json`. All reports explicitly state `human_validated: false`. Nothing is automatically adopted or pushed by the engine.

To execute, optionally commit, and push only on this experimental branch:

```sh
nix develop --command bash experiments/canonical-skeleton/local-cycle.sh --target w --seed 1 --max-evals 100 --publish
```

Omit `--publish` for an offline local run. The wrapper checks the exact branch and preexisting Git worktree state. It stages **only** experimental `results/latest/*`, never research files. It never force-pushes. This is deliberately a bounded, opt-in action, not a hosted CI job. Configure desktop runtime/performance before larger runs.

## Screening metric and why

The first-stage descriptor is **multiscale centerline similarity**. Render each editable SVG at an analysis size, apply several progressive blurs, binarize, skeletonize, normalize bounding boxes, then compare softened centerlines. Test reflection, quarter-turn rotation, bounded anisotropic scale and relative alignment. For each pair, use the **largest resemblance across simplification and transform levels**, so a minor decorative bend cannot hide essentially duplicated skeletons. At a second stage compare native 14/18/24-pixel rasters at three subpixel phases; these are native-height rasters, not upscaled simulation. The collision score is the maximum of structural and rescaled native-pixel scores.

Every candidate receives all 35 rival comparisons; every complete inventory is screened over all 630 pairs. Check all 10 digits, all 36 identities, and continuously update the complete set after an individual edit. There is no fixed catalog of allowed glyph structures and no rule that each identity must have a different *graph topology*: that constraint would force unnecessary shape complexity. Identity uniqueness is judged from normalized geometry and invariance, with adjustable thresholds. The metric **cannot guarantee perceptual distinctness** or aesthetic quality. It is a conservative proxy and must be calibrated on independent human wrong-identity responses before it can be scientifically justified. Explicitly negative fixtures (e.g. previously rejected T028 `w`/`v` and T030 `w`/`z`) are development regression checks, **not** untouched validation data.

Shape-context correspondence is a promising next feature, not implemented here: Belongie, Malik and Puzicha, *Shape Matching and Object Recognition Using Shape Contexts*, IEEE PAMI (2002), https://www2.eecs.berkeley.edu/Research/Projects/CS/vision/shape/pami.html. Compare this and skeleton graph-edit distance against actual human confusion before deciding weights. Do not optimize a proxy solely because it is convenient.

## Generator behavior

- **Active optimizer:** change existing editable SVG contour paths in place. No filled-contour-to-stroke conversion, no loss of original fill rules/counters, no templates, no new marks, and no Latin substitution. The old raster-centerline synthesis helpers remain only for diagnostics/tests; they are **not** used by `run`.
- Seeded bounded alternatives adjust one existing boundary extremity inward (preserving straight horizontal/vertical segments) or adjust one existing arc radius/curve handle. These are conservative experimental proposals, not a full topology synthesis architecture.
- **Hard source-integrity gates:** original primitive types, fills, strokes and subpath counts; connected components and counters at two source sizes; direct unaligned foreground overlap at least 0.90; native-size ink change at most 0.25 for each 14/18/24px phase; no added clipped ink; cumulative comparison with the immutable T021-G6 approved-1/2/3 baseline. Source fidelity and ink-ratio limits remain additional checks. Digits `1`, `2`, `3` are locked.
- Each proposed edit is re-rendered and screened against all 630 pairs using multiscale skeleton and native-image descriptors. Accept only if global collision excess improves beyond the existing bound, the worst pair does not worsen, and no new or existing flagged pair worsens on either channel. Record every rejection.
- Bounded evaluations terminate without silent gate relaxation, automatic retry, human-superiority claim, font promotion or any main-branch changes. This phase cannot establish human fluency or width superiority.

## Current limitations (before a useful general optimizer)

1. Current contour-preserving local edits cannot create or exchange nonlocal branches and counters, or execute reversible multi-glyph moves. Some genuine collisions may require such changes. Every accepted edit still requires visual inspection.
2. Native-size fidelity and source topology bounds prevent gross reconstruction errors but do not prove reading quality; their values are conservative development safeguards, **not calibrated human psychophysical criteria**. High overlap can still hide harmful distinguishing-feature loss.
3. The multi-scale cosine proxy is not validated against fully trained wrong-identity confusion, connected-word reading, crowding, comprehension or reading comfort. Scores and collision counts are **heuristics only**.
4. The legacy medial-skeleton stroke reconstruction may produce artifacts and is retained for failure regression tests, **not an accepted proposal operator**.
5. No width optimization, reassignment, production font, punctuation or changes to frozen Phase186 qualification, reserves or historical negative fixtures.
6. Any broader generator must preserve the immutable scientific acceptance contract and first validate its observer against genuinely independent human evidence.

## Changing the task with minimal model tokens

Tell Codex to read **only** `experiments/canonical-skeleton/HANDOFF.md`, `config.json`, the relevant test, and at most the top 10 pairs from the previous `results/latest/report.json`. Give an explicit target or failure type. Codex should change an algorithm, not redraw an SVG on every iteration. Run the single local-cycle command and inspect the small report. Use Git diff and targeted tests; do not copy historical conversation dumps into context.

## ChatGPT + GitHub Actions (public runner only, opt-in)

The experiment now has a separate .github/workflows/canonical-skeleton.yml workflow. The main research workflow remains unchanged. No GitHub-hosted job is allocated while the repository is private: the job condition requires a public repository, a [skeleton-run] commit message, a push to the exact experiment branch and a changed run-request.json. The Python validator then enforces an explicit valid request, an unmodified source parent and a request-only commit. Idle configuration or ordinary code/document commits never run it.

For an explicit free-hosted request in a public repository, ChatGPT can use the existing GitHub connector to read the latest branch commit and atomically replace only experiments/canonical-skeleton/run-request.json, with a commit message containing [skeleton-run]. A request has exactly these fields: schema=1, state=requested, kind=smoke or optimize, id=unique identifier, source_commit=full current branch SHA, seed=integer, target=identity or null, max_evals, max_changes, resume_from=null or previously committed run id. A smoke request uses max_evals=0, max_changes=0 and target=resume_from=null. An optimization request is capped at 8 trials and 2 accepted changes; changing these bounds requires a reviewed code change. Use a separate request commit, never include unrelated files. No user desktop or self-hosted runner is involved. The workflow refuses stale requests, duplicate result IDs, and unknown fields.

Execution installs a 17-package hash-locked CPython 3.13 wheel subset (from the verified research lock; excludes PyTorch) on standard ubuntu-24.04, with a 9-minute job timeout, serial concurrency and no retry/schedule. Python runs no per-proposal LLM calls. Output is written only to experiments/canonical-skeleton/results/cloud/runs/ID on the experiment branch and is retrievable through the GitHub connector. It includes summary.json, manifest.json with exact source commit/hashes/runtime, all_pairs.json, candidate.svg, chart.svg/chart.png, and native/blur/phase PNG specimens. Reports remain provisional: human_validated=false; partial improvements and complete failures are never research admission. Unsuccessful requests return a nonzero job status even if the complete evidence was published.

The owner made the repository public on 2026-12-10. Standard ubuntu-24.04 hosted runners are documented as free in public repositories; no billed or larger runner is used. Never switch to private hosted execution, a paid runner, artifact billing, or a self-hosted owner worker. Keep the request commit explicit. Request validation refuses locked digits 1/2/3, duplicate run IDs, self-resume, stale source, and mixed code+request commits. Non-qualifying optimizer errors are archived with their failure reason if rendering remains possible. Each run is capped at 32 generated files / 6 MiB to protect experiment-only Git storage.

**Expanded readiness verification (2026-12-10):** second public smoke request `smoke-public-20261210-02`, request commit `26392e5a783a90fc6a6bc74ba1990b4ff08d2971`, Actions run `48644468760` passed **all 35 tests** in 14.883 seconds and published 24 files at evidence commit `bf4a8755c252298f631336ba4b99ebbaf66cd602`. Tests include exact-commit gate negatives, locked-digit targets, selected transactional geometry tests, negative-result and fatal-error report preservation. No accepted glyph change. Subsequent bounded optimization and geometry regression runs are documented below.

**Cloud verification (2026-12-10):** smoke request `smoke-public-20261210-01`, request commit `fc152239433b3056f24b049085ac222ae7932c60`, Actions run `48643345013`, evidence commit `71106de3dae3bdadcbdee4713629ee16993e9936`. The public standard-runner job succeeded: 14 selected tests, baseline SHA/provenance, Python 3.13.5 + pinned Cairo/NumPy/SciPy/skimage stack, 630 complete pair scores, 36-glyph editable SVG and labeled SVG/PNG chart, native 14/18/24 px with three phases and blur comparisons. Exactly 24 evidence files were pushed to `results/cloud/runs/smoke-public-20261210-01/`. Machine screening flagged nine pairs at threshold 0.74; worst `i/z` 0.881445, `m/0` 0.877869. No optimization proposals or accepted glyph modifications occurred.

**Experimental outcome (2026-12-10):** initial `opt-20261210-01` superficially reduced nine flagged collisions to seven but its `i` reconstruction broke a filled glyph; never resume from or promote this invalid candidate. The old stroke-reconstruction code is no longer active. The source-preserving `opt-contours-20261210-01` and `opt-local-curves-20261210-01` each accepted zero changes; reasons are archived. New structurally targeted local edits passed `smoke-extremity-20261210-01` and `opt-extremity-20261210-01` accepted one `t` edit with strict shape gates: flagged pairs 9 to 8, `a/t` 0.788501 to 0.732771, `t/1` 0.790078 to 0.780618, worst `i/z` unchanged at 0.881445. The edit shortened the preexisting left arm of `t` (x=50 to approximately 74.30), retained 96.87% direct silhouette overlap, and changed at most 3.37% native ink. One proposed `i` edit was correctly rejected for introducing a `b/i` collision and worsening `i/r`; one `m` edit was rejected for worsening `m/0`. All outcomes remain provisional and nonqualifying; only the source-preserving result is eligible for any explicitly reviewed future resume.

For future ChatGPT sessions: consult `HANDOFF.md`, the latest `results/cloud/runs/opt-extremity-20261210-01/{summary.json,report.json,manifest.json}`, and the exact top-pair SVG/chart as necessary. Keep standard public GitHub-hosted runners, explicit request-only trigger commits, no automatic retry, no owner machine and zero paid compute. The Phase186 research blocker and independent reserves remain untouched.
