# Research operations

## Control plane

`AGENTS.md` defines permanent scientific constraints. `PROJECT_STATE.md` is the short active pointer, not an archive. Each phase includes a report, executable source, exact commands/seeds, independent tests and decisions. Git commits are the durable source provenance. Use one logical change per commit; prefer PRs for changes to a scientific acceptance protocol, solver architecture, immutable corpus or infrastructure. Routine experiment requests may be direct commits if branch policy permits.

Use issues for concrete counterexamples and unresolved defects, link the exact glyphs, matrices and run refs, and close them only with an independent regression. Use labels `observer`, `solver`, `synthesis`, `regression`, `infrastructure`, `blocked`; use milestones for meaningful architectural gates rather than every phase number. A single optional GitHub Projects board (Backlog / Ready / Running / Evaluate / Done / Blocked) is enough; don't duplicate issue state in another database. PR and issue templates are included. Monthly Dependabot updates only Actions references; changes must be reviewed and tested. Do not automatically upgrade scientific dependencies, acceptance thresholds or reference fonts.

GitHub releases/tags mark intentionally retained milestones; only independently qualified alphabets can be called releases. Source-indexed run tags are evidence, not release tags. Avoid making a private project public merely to obtain free Actions. No external experiment SaaS is required.

## Independent profiles

| Profile | Scope |
|---|---|
| `quick` | core integrity/collision smoke, solver and path-evidence fixtures, native attribution synthetic tests |
| `observer` | quick + structural correspondence and native geometry regressions |
| `solver` | quick + full rendering envelope and native resume regression |
| `synthesis` / `full` | all retained CI profiles |

These are test profiles, not evidence of human reading superiority. Targeted research should use the relevant profile plus new independent tasks. Before qualifying any production candidate, use the full profile and independent native, structural, contextual, lexical and visual tests. The active observer still lacks adequate specificity; no Phase 109 candidate qualifies.

`ci/experiment.json` has `request_id` (unique, readable), `suite`, `max_runner_minutes` and `experiments` (independent shards). Each shard has `id`, `steps` (ordered Python entry points under `phaseNNN/` or `ci/`, args array, timeout seconds), optional `resume_capable: true`. Use a fresh seed per *whole alphabet*, never one seed per letter. Split independent configurations, seeds, corpus partitions and fixed-pair audits into parallel jobs; keep coupled 36-identity optimization inside one job. Avoid partitioning glyph identities into independently solved alphabets. No evolutionary search or shape bank. An example is included but not activated.

Run `python ci/run.py --validate-only` before committing a request. A plan reserves setup, execution and publication time for every shard. Up to two hosted shards run concurrently, but their minutes sum. Each shard has a storage cap; keep large transient buffers in scratch and publish compact matrices, exact program geometry and checkpoint state. The full protocol and all experiment requests are read from the source commit. Never overwrite an old result branch.

## Evidence registry

`python ci/registry.py list` lists immutable source-indexed result refs. `python ci/registry.py find` finds a completed, fully reverified result for the current source commit/request. `python ci/registry.py show RUN --source SOURCE_SHA` displays its index. `python ci/registry.py export RUN DIRECTORY --source SOURCE_SHA` checks out exact evidence into a new directory. `python ci/registry.py compare SOURCE_SHA/RUN SOURCE_SHA/RUN` displays standardized metrics grouped by protocol; it does not rank candidates globally. Registry indexing is Git's content-addressed object store plus source-keyed lightweight tags, not a new database. Tags are immutable by convention and atomic create-only publication; enable protection where your plan allows it. Git may retain historical objects after deletion; don't commit secrets or unbounded raw arrays.

`--reuse` on the local entry point or the hosted dispatch `reuse_existing` option locates complete prior evidence for the exact source commit and request; no new computation is asserted. Default automatic pushes are fresh requests. Use a fresh request or disable reuse for independent replication, dependency changes or hardware comparisons. Reuse is conservative across commits: even a documentation change creates a different commit and therefore cannot be silently reused. File hashes and Git blobs are content-addressed; no unsafe approximate deduplication.

Metrics: emit `.ci-output/.../metrics.json` as a list of objects with `candidate`, `metric`, finite numeric `value`, `unit`, `direction` (`higher`, `lower`, `diagnostic`), `protocol` (versioned method including thresholds, scale and conditions), and `evidence` (relative file path next to the metric file). Use unique candidate/metric/protocol/unit keys. The publisher extracts the known Phase109 independent audit fields when present, preserves raw evidence and renders chart/specimen images inline. Different protocols remain separate; no comparison by metric name alone. Missing evidence is not zero. The publisher never qualifies a candidate. Archive-only data may be inspected but never called a fresh run.

## Resume contract

Long jobs must periodically save full optimizer, geometry, duals, step, RNG state and any schedule/basis/active-set data needed to reproduce their trajectory. Save before the time budget, not at final export only. Use `ci/checkpoint.py` via `sys.path` rooted at the committed archive. `save(payload_bytes, step, format_id)` atomically updates the first task's checkpoint. `resume(format_id)` validates and returns `(header, payload)` or `None`. Use explicit JSON/NPZ or another audited safe serialization; do not unpickle arbitrary remote evidence. The runner sets the checkpoint environment only for the first task of an experiment with `resume_capable: true`. Following audit tasks rerun on delivered geometry. Resume is restricted to an unfinished first task, exact source/request/shard/task and digest, not completed rejected alphabets. Changes to code or request require a fresh run; a future explicit migration protocol would need independent compatibility tests. Cross-backend resume records whether the environment matched; the solver must reject incompatible numerical state when exact reproducibility is required.

For a local unfinished run: `python ci/local.py --resume-from .ci-work/OLD/results --publish` on the exact committed source. For hosted: dispatch the same source at `main` with `resume_run_key=OLD`, no reuse. If `main` has advanced, use a separate local checkout of the original SHA; don't revert `main` just to resume. A hard cancellation, machine crash or quota cutoff before upload may lose the newest checkpoint. Use short jobs, intermediate durable checkpoints and local scratch. The archived Phase109 generator is not resume-capable; future solver implementation must use the API and prove restart parity. This infrastructure does not alter its scientific behavior.

## Preserve evidence

The imported `SHA256SUMS_PHASE109` is permanently fixed. `python ci/freeze.py phaseNNN/test.py phaseNNN/fixture.json ...` extends the append-only `ci/frozen.json` after a phase is reviewed. It never rewrites prior digests. Fast PR/local guards verify immutable bytes, and PR guard rejects changes to previously frozen digests. A reviewed candidate correction belongs in a new file/version; don't rewrite the negative fixtures. Preserve old tests even if a new observer replaces their role. Keep the permanent corpus/fixture set in Git as long as it stays small; for large externally licensed inputs store versioned hashes and acquisition instructions. Git LFS, GitHub Packages or a private object store can be added only when measured repository growth warrants it (separate quotas and credential complexity); current data fit ordinary Git. Never store font binaries in deliverables.
