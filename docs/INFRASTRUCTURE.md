# Infrastructure implementation and remaining work

Permanent constraints: repository stays private, zero paid GitHub usage, no paid/external compute, no synthesis until independent scientific gates pass. Owner confirmed no payment method attached; no further billing configuration required. Explicit bounded hosted requests may use the included allowance; temporary ChatGPT compute with direct Git/connector publication is the preferred fallback. Owner hardware is optional and not a scientific prerequisite. Routine PR checks remain opt-in.

## Implementation

| Area | Implemented | Remaining verification/work |
| --- | --- | --- |
| Dependencies | Exact 28-entry official wheel hash lock, hash-enforced hosted install and pip check verified; pinned Nixpkgs and flake; native/font/runtime fingerprints | Nix evaluation and cross-backend rendering/solver parity |
| Recovery | Shared append-only job claims, exact-source reuse and post-claim recheck, byte-identical completed-shard inheritance, original evidence lineage, local checkpoint+manifest mirror, deliberate bounded yield, verified Git result registry | Actual multi-shard interrupted research run; real solver checkpoint serialization and parity; hard hosted cancellation before upload remains unrecoverable |
| Efficiency | One installed runtime for short plans (combined timeout <=40 minutes); bounded matrix for larger plans; local parallel independent shards, thread allocation, content-addressed cache, resource audit deduplicates inherited runs and separates exact source/runtime/protocol | Actual batch/matrix timing, measured budget calibration, integrate cache and proven early infeasibility only for validated algorithms |
| Worker and backup | Disabled-by-default NixOS worker, direct Git polling, encrypted bundle backup and verified restore tool; synthetic bundle restoration passed | Optional owner-authorized worker/backup and restore drill; not a research prerequisite |
| Tests | 23 dependency-free contract tests and toy graph property/metamorphic/mutation checks; actual synthetic checkpoint/restart, Git publish/export/reuse and single-artifact roundtrip passed | True held-out observer, solver restart and numerical parity; full scientific matrix and batched recovery, simultaneous lease stress |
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
