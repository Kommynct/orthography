# Canonical-skeleton experiment — cloud-only optimization handoff

Verified 2026-12-10. **Read this file, then only the exact implementation/evidence needed.** Repository: `Kommynct/orthography`, branch: `experiment/canonical-skeleton-local-v1`. This is a separate user-authorized experiment. Never modify `main`, accepted inventory, research protocols, human reserves, negative fixtures or Phase186 qualification. Research synthesis remains blocked in the main project. No production font.

## Confirmed cloud-only infrastructure

Repository is **public**. Standard GitHub-hosted `ubuntu-24.04` runners are free for public repositories under current GitHub documentation; never substitute larger/paid, self-hosted or private-repo runners. No owner desktop or local machine is needed. `.github/workflows/canonical-skeleton.yml` is already active on this experiment branch; it uses explicit push-triggered `run-request.json` updates, no general workflow dispatch, no schedules, no automatic retries and serialized jobs. Normal commits do not start compute.

Latest **verified full smoke**: source commit `3f154f6d81cfb739124f1697e078863e4e2e4cc1`; request commit `26392e5a783a90fc6a6bc74ba1990b4ff08d2971`; Actions run `48644468760` (successful, 35 unit tests); evidence commit `bf4a8755c252298f631336ba4b99ebbaf66cd602`. The 24 files in `experiments/canonical-skeleton/results/cloud/runs/smoke-public-20261210-02/` include `summary.json`, `manifest.json`, `all_pairs.json`, editable `candidate.svg`, full labeled `chart.svg`/`chart.png`, native 14/18/24px and three-phase blurred/unblurred specimens. The manifest records exact source tree, seeds, input/config/code hashes, Python/Cairo/package versions and output hashes. Tests include request negative cases, bounded transaction tests, and failure-evidence preservation. A smoke run is **not** an optimization result.

Baseline is **T021-G6**, with only approved three curved bands for `3` and large open-circle `1` and `2`. The initial proxy flagged nine pairs at threshold 0.74; worst `i/z=0.881445`, `m/0=0.877869`, then `t/1`, `a/t`, `p/4`, `1/9`, `a/1`, `i/r`, `0/5`. Scores are heuristics, **not human wrong-identity probabilities**. Digits `1`, `2`, `3` are locked.

## Start the first real optimization

1. Verify the current branch head and public visibility through GitHub connector. Read `AGENTS.md`, `PROJECT_STATE.md`, `docs/CONTRACT.md`, `docs/COMPUTE.md` for constraints; within this authorized experiment read `experiments/canonical-skeleton/{README.md,config.json,engine.py,cloud_request.py,cloud_runner.py,test_engine.py}`, then the compact latest `summary.json` and `manifest.json`. Fetch chart or top pairs only as needed.
2. Make any necessary, isolated algorithm improvements in normal code commits; these do not dispatch compute. The existing one-glyph deterministic engine is permitted to begin testing. Priorities: progressive simplification of essential skeleton structure, subtle-curvature-collapse regression (T030 `w`/`z`), complete 630-pair and native-size gate, structured rejection reasons, no new glyph family bias; expand reversible multi-glyph updates if single-glyph moves stall. Run deterministic tests via GitHub Actions smoke if a code change affects infrastructure.
3. When ready, create a **separate request-only GitHub commit** updating `experiments/canonical-skeleton/run-request.json`; its commit message MUST contain `[skeleton-run]`. Set the `source_commit` field to the **full exact branch HEAD before making this request commit**. A suggested initial request is:

```json
{
  "schema": 1,
  "state": "requested",
  "kind": "optimize",
  "id": "opt-20261210-01",
  "source_commit": "<FULL_CURRENT_EXPERIMENT_BRANCH_SHA>",
  "seed": 1,
  "target": null,
  "max_evals": 8,
  "max_changes": 1,
  "resume_from": null
}
```

The validator checks request-only parent, exact source SHA, unique result ID, bounds (at most 8 evaluations/2 accepted changes), locked digits and prior candidate provenance. Always use a new ID for each request. Do not combine with code/docs changes. Repository must remain public and runner standard.
4. Retrieve `/actions/runs` status via GitHub connector and inspect the new `results/cloud/runs/ID/summary.json` and `manifest.json` on the branch. Read full `report.json` only when investigating failures. **A workflow conclusion of failure can be an intentional, fully archived negative optimization result** (exit 3 for no full proxy pass); inspect the committed output before deciding anything. If runner/dependency failure occurs before publication, inspect job steps/logs; do not invent results or automatically retry.
5. Verify every provisional change against the complete 36-glyph inventory, transformed/blurry/native-size comparisons, all nine baseline collisions, the `1/2/3` locks, source fidelity and any new regressions. Only resume from a reviewed and explicitly chosen prior `candidate.svg` using `resume_from`. For each retained candidate report exact source, config, seed, changed identities, worst pair, collision count, rejection reasons and full chart. Continue only through explicitly requested bounded jobs.

## Scientific and operational boundaries

Human fluency, comprehension, accuracy and comfort remain primary, then horizontal width without sacrificing any primary reading outcome. Preserve English spelling, 36 identities, uppercase generic indicator, and original baseline provenance. Do not introduce fixed banks, Latin replacements, arbitrary features or decorative repeated hooks. A machine similarity improvement is **not** proof of human superiority. Current proxy lacks validated trained-reader confusion, sequence crowding, robust joint topology creation and human calibration. Keep these distinct from enforceable code invariants; preserve research reserves and historical negative evidence.

Do not use the owner's machine, spend money, change repo to private during hosted execution, modify `main`, or dispatch automatic repeated optimization. If infrastructure breaks, fix it on the experiment branch and revalidate with a new explicit smoke request, not an unbounded compute run. Leave a compact updated handoff describing actual successes and failures.
