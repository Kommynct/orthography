# Compute — open only for execution/recovery

## Active execution policy

ChatGPT and GitHub integration only. Repository already public; use verified free public CPU Actions for execution and connector operations for bounded development and exact commits. No owner machine, paid runner, self-hosted runner, schedule or automatic retry. If free execution is unavailable, preserve/defer; do not switch backend or visibility. Verify actual runner, dependency versions, source/request pins and results. Keep restricted raw inputs out of public archives.

Canonical-skeleton experiments use their reviewed push-triggered workflow and fresh exact request JSON; inspect workflow before committing a unique request. Historical requests and completed runs are not dispatch authorization. Test/preflight failure is archived, not automatically retried.

## Historical generic CI interface (on demand)

The following retained generic tooling applies only when compatible with active cloud-only policy and fresh reviewed request. Old private-runner budget, alternate compute and owner-worker routes are not current authorization. [Previous full compute guide](https://github.com/Kommynct/orthography/blob/da6a4b862ef2a5b02358b891aacc40033b7ec596/docs/COMPUTE.md).

## Prepare / execute
- Check prior exact evidence/claim. Fresh reviewed `ci/experiment.json` schema in RESEARCH.md. Idle not runnable; old hosted marker last dispatch, not pending. `python ci/run.py --validate-only`; commit exact source/request. `python ci/run.py --plan` checks tracked archive. Editing the generic experiment plan does not itself dispatch the generic hosted request.
- Historical direct Git (authorized ChatGPT environment only): `python ci/local.py --backend chatgpt --publish --reuse`. Offline omit publish/reuse, coordinate claim, keep .ci-work/RUN/publication. Same source/request hash for recovery/reuse. Omit reuse only intentional replication.
- Hosted explicit: `python ci/dispatch.py write hosted`, commit generated ci/hosted-request.json (push trigger); or manual Orthography research on main. Slim plan/publish; short compact batch ≤40 min if cheaper; ≤2 independent parallel shards; regressions first, all 36 coupled. Per shard ≤24 MiB/1000 files, transient scratch, one-day transport artifacts, Git durable. Verify actual result, no repeated identical work.

## Source and runtime
`python ci/guard.py` / `--base BASE` archive/history; infra changes only ci/test_runner.py and ci/integration_probe.py --synthetic-environment --out NEW_DIR. Hosted x64 Python 3.13.5, 28-entry ci/hosted.lock, ci/font_runtime.py pins fonts, environment.json reference, actual fingerprints in manifests. Historical parity not future parity. Stdlib nonqualifying. No repeated setup without blocker.
- Restore bundle: `python ci/source_bundle.py restore BUNDLE_DIR NEW_CHECKOUT --commit TRUSTED_SHA --tree TRUSTED_TREE`.
- Connector linear delta: `python ci/connector_bridge.py PACKET.json --commit TRUSTED_SHA --tree TRUSTED_TREE`; schema1 {commit,changes}, each {path,mode,sha,base64} or {path,delete:true}. Independently verify original commit/tree/blob/mode; no synthetic provenance. Unsupported commit requires exact bundle. Prefer retained bundle/delta. Optional hosted explicit `python ci/dispatch.py write hosted --source-only` or manual source_only:true; --export-source for real request. Source-only no claim/research; retrieve before expiry. No credentials or persistent sandbox assumption.

## Claim / publish
`python ci/lease.py status`; claims/REQUEST_SHA256 append-only. acquire RUN BACKEND only absent/verified released; release ACTIVE_COMMIT only exact inactive. Legacy schema1 active; schema2 {schema:2,state:"active",source_commit,request_sha256,run_key,backend}; release same identity state:"released", released_claim:ACTIVE_COMMIT, parent active. CAS fast-forward; never steal/force. Failure retains claim until confirmed inactive/evidence inspected. Offline uncoordinated only verified no other active execution.
`python ci/publish.py --source RESULTS --run-key KEY` exact original checkout. Offline publication/results and connector-packet.json contain paths, SHA256, Git blob hashes/modes/result tree. Create matching blobs, results-only tree verified, commit then immutable evidence/SOURCE/RUN branch (direct Git also research/SOURCE/RUN tag). Re-read ref/index, release matching claim; never overwrite. Transfer wrapped base64 with size/SHA256/Git blob hash, aggregate Files line windows in connector invocation, verify returned blob; avoid chat payloads. Preserve failed/pending bundle; no omission.

## Recover unfinished only
`python ci/registry.py list --source SOURCE_SHA`, show RUN --source SOURCE_SHA, export RUN NEW_DIR --source SOURCE_SHA; find fully verifies reusable shards; compare SOURCE/RUN SOURCE/RUN. ci/dashboard.py EXPORT/results --out evidence.html. No full remote history unless needed.
Exact checkout/source/request; release verified inactive claim. `python ci/local.py --backend chatgpt --recover-from OLD_RESULTS --publish` inherits completed manifests byte-identical, --resume-from only compatible unfinished first-task checkpoint. Offline omit publish. Hosted manual resume_run_key only same main/batch; matrix recover local. Never revert main. ci/checkpoint.py save/resume/yield exit75 (checkpointed, not pass); hard cancel before upload loses unfinished, bounded chunks. Optional ORTHOGRAPHY_CHECKPOINT_MIRROR_ROOT + ci/checkpoint_recovery.py. No owner hardware needed.

## Optional
ci/resource_report.py exact measured resources, ci/parity.py independent output, ci/cache.py deterministic intermediates not acceptance, ci/audit_repo.py storage, ci/deps_review.py advisory IDs. Nix owner worker/backup routes retained for history, not authorized by current cloud-only policy. No paid rulesets, local guards not server enforcement. Profile real research, exact differential tests/incremental evaluation with all final gates.

[Previous full version](https://github.com/Kommynct/orthography/blob/f9668423934fcf162ad419739c45b952964c5405/docs/COMPUTE.md).

