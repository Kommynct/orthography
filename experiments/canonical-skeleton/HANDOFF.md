# Codex handoff: canonical-skeleton experiment, local-first

Repo: `Kommynct/orthography`; branch: `experiment/canonical-skeleton-local-v1`. **Never work on `main` for this experiment.** Main `AGENTS.md`/`docs/CONTRACT.md` remain binding outside this explicitly authorized isolated experiment. Do not touch accepted glyph inventory, research Phase186 state, independent human reserves, negative fixtures, or qualification/acceptance protocol.

## Goal
Implement an automatically improving 36-glyph digital English alphabet while respecting trained-reader recognition, readability, and comfortable prose before width; optimize geometry and simplicity only without sacrificing recognition. Baseline is exact T021-G6 from the attached archive, with approved large open circles on `1`/`2` and three-band `3` only. No Latin borrowing or selected historical failed designs as automatic proposal seeds. Keep character assignments, uppercase generic-case mechanism and spelling. No font production yet.

## Current implementation

Read `README.md` and `config.json`; consult `engine.py`, `test_engine.py` only when changing the algorithm. `engine.py` supplies source SHA checks, actual rasterization, progressive blur + medial thinning, canonical transformations including reflection/scale, native-size collision checks, editable SVG centerline reconstruction, one-glyph transactional mutations, a bounded accept/reject loop and compact machine reports. It is a useful prototype, not a guaranteed solver or validated human observer. Human qualification is deliberately impossible via these tests alone.

## Required next engineering sequence

1. **Audit validation, not glyphs.** Build an independent hand-labeled set of user-rejected pairs and clearly distinct controls. Measure worst-pair retrieval and rejection errors on source/family-separated fixtures. Preserve independent research reserves untouched. Test the known T028 `w`/`v`, T030 `w`/`z`, exact/mirrored/scaled clones, erased hooks, counter collapse, detached spur, digit-only cases, crowded trigrams and realistic rendered words. Never tune directly on untouched controls.
2. Replace fragile pixel-trace graph construction with stable subpixel vector centerline/medial graph reconstruction. Measure graph correspondence, branch/loop ownership, curvature, segment and junction necessity, and identity-preserving simplification after native raster. Prefer adaptive geometry and free cubic Beziers; do not add fixed families, templates, quotas or arbitrary marker features.
3. Implement genuinely nonlocal **joint** topology proposals and optional character-identity reassignment only after later explicit approval. Current one-glyph transactions are accountable but insufficient when two glyphs must coordinate. Support reversible batched proposals with a complete-inventory non-regression gate and explicit accounting of every changed glyph.
4. Separate hard invariants (36 identities, preserved source, transforms, zero duplicate/blank, no source leakage, immutable negatives) from probabilistic human-validation claims. Configurable thresholds have versioned evidence, with no hidden automatic relaxation. Include all 630 rival pairs, digit-only sequences, native phases and optical tests.
5. Add per-candidate rendered full labeled chart, native 14/18/24px specimens, blur, mirror and contextual sequence diagnostics. Do not create arbitrary glyph art through image generators. Maintain a compact rejection ledger; do not commit enormous per-iteration artifacts.
6. Keep execution local, deterministic and bounded. No Codex token usage per proposal, background OpenAI calls, self-hosted GitHub runner or paid job. A manual `--publish` may push results **only** to the exact experiment branch, never accepted inventory. GitHub CI/compute integration is deferred until owner specifies desktop and cost details.

## Operating loop

Run `nix develop --command python experiments/canonical-skeleton/engine.py verify`; run unit tests. For a targeted single-glyph improvement, use `nix develop --command bash experiments/canonical-skeleton/local-cycle.sh --target w --seed 1 --max-evals 100` and inspect `.ci-work/skeleton-run/report.json`. Explicitly add `--publish` if authorized to push the local report and candidate to this experiment branch. If no permitted candidate exists, report an honest blocker and an actionable architecture change; never substitute a new hook, Latin lookalike or arbitrary dot.

## Release criteria for a future qualified design (NOT met)

Do not claim a strict upgrade to Latin or human-readable superiority until blinded, preregistered, fully learned, independent reader results on reading speed, accuracy, comprehension and comfort qualify against the best relevant typography. A high machine score is only evidence that one modeled defect was avoided, not proof of aesthetic quality or fluency. Retain unfavorable outcomes and all original SVGs.

## Cloud-only continuation (newer authorization)

User requires no desktop and absolutely no spending. Run-request and public-only GitHub Actions infrastructure is staged separately from research main. Exact new files: .github/workflows/canonical-skeleton.yml, experiments/canonical-skeleton/{cloud_request.py,cloud_runner.py,test_cloud_request.py,cloud.lock,run-request.json}. Start by reading README cloud section plus compact summary.json for the latest run. Do not read full history.

Workflow starts only on a public standard GitHub-hosted runner after an explicit run-request-only commit with [skeleton-run]. Commit requests via GitHub connector; never manually dispatch Actions or use the user's computer. Private repo produces no job. Owner made this repo public. **Verified smoke succeeded** on 2026-12-10: Actions run 48643345013, source fc152239433b3056f24b049085ac222ae7932c60, result commit 71106de3dae3bdadcbdee4713629ee16993e9936. Read results/cloud/runs/smoke-public-20261210-01/summary.json and manifest.json first; 630 scores, chart and 14/18/24 native images are available in that folder. 14 tests passed, nine proxy-flagged identity pairs, no optimization or human qualification. Further optimization requires an explicit new request; cloud optimization and multi-glyph upgrades are not yet verified.

Current engine still lacks joint reversible multi-glyph proposals and a validated human confusion observer. The T030 w/z test is a development negative fixture, not sufficient evidence of human reading advantage. Preserve Phase186 research stop.
