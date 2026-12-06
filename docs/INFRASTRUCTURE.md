# Infrastructure implementation and remaining work

Permanent constraints: repository stays private, zero paid GitHub usage, no paid/external compute, no synthesis until independent scientific gates pass. Owner confirmed no payment method attached; no further billing configuration required. Explicit bounded hosted requests may use the included allowance; temporary ChatGPT compute with direct Git/connector publication is the preferred fallback. Owner hardware is optional and not a scientific prerequisite. Routine PR checks remain opt-in.

## Implementation

| Area | Implemented | Remaining verification/work |
| --- | --- | --- |
| Dependencies | Exact 28-entry official wheel hash lock, hash-enforced hosted install and pip check verified; pinned Nixpkgs and flake; native/font/runtime fingerprints | Optional Nix evaluation; method-specific parity for new science |
| Recovery | Shared append-only job claims, exact-source reuse and post-claim recheck, byte-identical completed-shard inheritance, original evidence lineage, local checkpoint+manifest mirror, deliberate bounded yield, verified Git result registry | New scientific solver checkpoint semantics; hard hosted cancellation before upload remains unrecoverable |
| Efficiency | One installed runtime for short plans (combined timeout <=40 minutes); bounded matrix for larger plans; local parallel independent shards, thread allocation, content-addressed cache, resource audit deduplicates inherited runs and separates exact source/runtime/protocol | Measure new scientific workloads; integrate cache and proven early infeasibility only for validated algorithms |
| Worker and backup | Disabled-by-default NixOS worker, direct Git polling, encrypted bundle backup and verified restore tool; synthetic bundle restoration passed | Optional only; not planned for normal research |
| Tests | 25 dependency-free contract tests and toy graph property/metamorphic/mutation checks; actual synthetic checkpoint/restart, Git publish/export/reuse and single-artifact roundtrip passed | Independent Phase 110 held-out observer and new solver restart/numerical parity; measure scientific workloads |
| Research | Versioned immutable acceptance protocol, hypothesis registry, prerequisite gates, separate qualification state, prior failure ledger and next actions | Phase 110 observer and solver work; no human/production qualification |
| Evidence | Source-indexed lineage, manifests, protocol-specific metrics/uncertainty, paired ablations, historical search, AST import map, corpus provenance/license inventory | Actual ablations and corpus licensing review; no population inference from seed replicates |
| Reporting | Offline filterable integrity-checked dashboard, original/inherited lineage, protocol-specific measurements, counterexample index and worst-pair SVG, chart/specimen links, raw evidence | New scientific evidence after prerequisites |
| Security | Read-only computation, scoped claim/publish writes, local hook, likely credential scanning, optional OSV review, isolated environment | OSV review and local hook/worker installation; no full sandbox claim |
| GitHub | Explicit verification workflow, reusable runtime/compute action, opt-in PR checks, issue templates and tracking issues | Private server rulesets/required checks/attestations unavailable without paid plan; excluded. Projects/milestone/admin changes not exposed by connector; use issues and docs |
| Handoff | AGENTS, PROJECT_STATE, machine-readable state/status, history search, decision records | Maintain each research change |

## Verification evidence

| Run | Scope | Result | Measured runner execution |
| --- | --- | --- | ---: |
| [47673828530](https://github.com/Kommynct/orthography/actions/runs/47673828530) | Original hosted bootstrap, prior batch | Four core tasks passed; publication failed from single-artifact flattening. Original ZIP recovered; no rerun | See original job records |
| [47676147112](https://github.com/Kommynct/orthography/actions/runs/47676147112) | Archive guard, 15 contracts, official wheel metadata | Passed | 7s |
| [47676364147](https://github.com/Kommynct/orthography/actions/runs/47676364147) | 16 contracts, exact lock compare, hash-locked install, pip check, synthetic checkpoint task | Lock and install passed; final task bytes matched; integration uncovered JSON tuple/list mismatch in recorded environment | 84s |
| [47676620634](https://github.com/Kommynct/orthography/actions/runs/47676620634) | 18 contracts, repaired provenance, dependency-free actual subprocess restart, Git publish/export/reuse, dashboard, real Actions upload/download | Passed | 16s |

The three new explicitly requested jobs total 107 seconds of recorded runner execution (not the account's billed/rounded usage). Full runtime reinstall was intentionally avoided for the final orchestration test because prior locked installation succeeded. No scientific computation or qualification occurred. The final test used an explicitly synthetic environment record; no claim of actual cross-machine scientific parity.

Official wheel lock SHA256: 80845f82d9826a25f4524ca58946ac3208fead7c58ead392410b9f5165089b8c. Source wheel filenames observed from bootstrap and hashes retrieved from official PyPI/CPU Torch indexes. The committed lock matched a fresh retrieval twice and the exact installation succeeded. Historical DejaVu and Liberation font hashes still differ from hosted fonts; no exact native rendering equivalence.

Original bootstrap artifact 15998530302, 3,835 bytes, SHA256 50a7b21ce80896c814e1ac264321154eda19b180c5cd61d1f618f894e4199482, retained on recoveries/47673828530-1; all five payload digests independently matched. Failed result ref unchanged.

## Usage

- Normal research: reviewed code + explicit ci/experiment.json request; no automatic expensive code-edit runs.
- Cheap infrastructure verification: `python ci/guard.py --base HEAD^; python ci/test_runner.py`; hosted explicit workflow if included usage available.
- Recover local incomplete result on exact source/request checkout: `python ci/local.py --backend chatgpt --recover-from OLD_RESULTS --publish` after verifying and releasing inactive old claim. Use --resume-from only for compatible unfinished first-task checkpoints.
- Offline report: `python ci/dashboard.py EXPORT_A/results EXPORT_B/results --out evidence.html`.
- Backup/restore: see docs/COMPUTE.md. Never commit keys or expose data.
- On exhausted hosted allowance: temporary ChatGPT compute with direct Git or authorized evidence transfer; defer if unavailable. No purchase, public conversion or payment method attachment.

## Outstanding issues

- [#2 Remaining infrastructure validation](https://github.com/Kommynct/orthography/issues/2)
- [#3 Independent observer and solver validation](https://github.com/Kommynct/orthography/issues/3)
- [#4 Optional owner-side local worker and backup setup](https://github.com/Kommynct/orthography/issues/4)
- [#5 Real batched/matrix research recovery and performance validation](https://github.com/Kommynct/orthography/issues/5)

## Policy audit after ChatGPT fallback decision

The active compute control plane now separates request creation from execution. Only a matching hosted marker or deliberate manual dispatch starts hosted work. Optional owner worker ignores requests without its own matching marker. Plan/persist use Slim; both matrix paths honor selected runner; batch recovery inherits completed shards; new artifacts retained one day; planner checks repository active storage as well as rounded compute estimate. Dedicated owner setup is optional. See docs/COMPUTE.md for the single authoritative operational policy. Existing verification results above apply to the source commits actually tested; new execution-path verification is tracked separately.

## Compute-policy audit verification (2026-12-06)

- [47678152936](https://github.com/Kommynct/orthography/actions/runs/47678152936): real compact stdlib development plan, batch and persistence on Slim all passed; 22 infrastructure tests passed. Measured 44 runner seconds across three jobs (23+9+12), conservatively three rounded Slim minutes/$0.006 allowance equivalent. Repository ledger estimate after this run: $0.066, not authoritative account billing. No scientific tasks or release qualification.
- Exact source bundle from that run restored inside network-isolated ChatGPT; source commit/tree and historical hashes verified. An exact connector delta then reproduced b534f1ed4b954c5c300ac8072bc69c7a9cfd6f43 and tree 696b53ba773466de28e4510ce3016d607711bc50 without Actions. All 23 current infrastructure tests passed locally.
- Real ChatGPT-only development run published via the connector: [result index](https://github.com/Kommynct/orthography/blob/e7394770dc1d43298c72eae798e2782d1be1f39c/results/index.json). Result tree matched the verified local tree f9e7830964b5fb40be76baa3b6a84c38a51c9e7b; matching active claim released with CAS at 2e16570856aa4792a44e17a28ad3ef50c37257d4. No additional hosted jobs. Stdlib development evidence is explicitly unqualified.
- Temporary ChatGPT execution requires available compute and exact source. Retain private source bundle and use verified connector deltas for subsequent small commits; do not depend on persistent sandbox storage. Owner hardware remains optional.
- Remaining: full scientific native/font/solver parity, actual scientific multi-shard recovery and large matrix integration, simultaneous claim stress, independent observer and solver validation. New connector-compatible claim/registry code is tested locally and through real connector publication; the hosted workflow with that latest revision has not been rerun. Phase 109 remains rejected; no synthesis authorized.

## Final operational verification (2026-12-06)

- [Hosted matrix 47679681773](https://github.com/Kommynct/orthography/actions/runs/47679681773): intentional incomplete run, all actual Slim jobs. Plan, development regression and one experiment succeeded; second experiment yielded at step 4. Publication retained every original shard and marked incomplete, with no claim release. All three artifact manifests matched the durable index. 67 runner seconds across five chargeable Slim jobs (five rounded minutes, $0.010 allowance equivalent).
- [Recovered result](https://github.com/Kommynct/orthography/blob/a8a1486e3e94fa8b4141aee6ad4f530ba9c00fbd/results/index.json): ChatGPT resumed only the unfinished shard from step 4 to 8. Two completed manifests and inventories remained byte-identical. Independent integer oracle matched 418785795. Connector published exact tree 8630f66fd23a84c5a86465ee78b75f3bc037898d; append-only claim released at bae9b2d64bc8b1b87f5bd895a0e6b27cdc7003d7. No hosted recomputation. This is synthetic infrastructure evidence, not a new solver qualification.
- [Locked parity 47679682018](https://github.com/Kommynct/orthography/actions/runs/47679682018): verified official Debian package hashes, extracted only into temporary storage, matched all three historical font hashes. ChatGPT and hosted same source 6af330b603b30c794713e89b2a2612527bc1869b both match historical Python 3.13.5 and all nine package versions. 108 normalized native outlines, areas (maximum delta 0), 324 glyph masks/advances at 12/24/48 px, historical Phase 104 full solver JSON (including 29-evaluation restart trajectory), and nine numeric checkpoint arrays were exact across backends. Solver report also exactly matches frozen historical JSON. Both FreeType 2.14.3 and GEOS 3.13.1; glibc 2.41 vs 2.39 and Cairo 1.18.4 vs 1.18.0 differ. Solver step time 38.620s ChatGPT, 26.728s hosted; 115 hosted runner seconds (two rounded standard minutes, $0.012 allowance equivalent). Neither entire environments nor future methods are asserted bitwise equivalent.
- Full raw parity records frozen in [runtime-parity-6af330b.zip](../ci/verification/runtime-parity-6af330b.zip), SHA256 70a1d93632d7444cf22437f5c397b4e573f4561af68c93afd0a41bb6ddbcc152; local JSON a3d6186b514c8df1d494767c3daf0daac84cb9732cecde9b8fca0b536628210a and hosted JSON 5815309a88d1e4078b4a6d0648dfdc2387cb61cb16dceaa00c6eb8cb4643b65f. No font files stored. Extract into scratch and use `python ci/runtime_parity.py compare CHATGPT_JSON HOSTED_JSON --require-exact`. Strict completeness checks prevent absent glyphs, masks or arrays from being counted as exact.
- Concurrent claims: two rounds of six simultaneous acquisitions against a test bare Git remote, two simultaneous releases per round; only one CAS winner each. Unique temporary fetch refs remove shared FETCH_HEAD races. Registry tests include connector branch-only and deduplication; full 25 dependency-free tests passed without skips in ChatGPT. Claim transitions also exercised on actual private GitHub refs.

- [Source-only dispatch 47680452104](https://github.com/Kommynct/orthography/actions/runs/47680452104): success; exact private source bundle exported, only the Slim plan ran (17 seconds, one rounded minute, $0.002 allowance equivalent). Batch, regression, experiment and persistence all skipped. No claim or research computation needed. Final verification used eight rounded hosted minutes ($0.024 allowance equivalent across five matrix Slim minutes, two standard parity minutes and one source-only Slim minute); actual account usage is not accessible.

Infrastructure is ready for Phase 110; no owner action, paid services or dedicated local worker required. Do not continue generic infrastructure expansion. Remaining limitations: scientific workload-specific convergence, actual Phase 110 solver checkpoint semantics, method-specific cross-runtime validation, independent observer/solver/reading qualification, optional owner Nix/backup setup, GitHub account quotas and hard cancellation before upload. Test new methods as part of research rather than run unrelated expensive infrastructure replays. The exact font and native parity checks above cover bounded fixtures, not all possible workloads. Legacy Phase 104 serialized solver fingerprint includes the full Python build string; exact numeric parity does not assert direct acceptance of a different-runtime checkpoint. Checkpoint implementations must independently validate compatibility.
