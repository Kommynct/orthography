# Infrastructure implementation and remaining work

Permanent constraints: private repository, zero paid GitHub usage, no automatic paid or external compute, no new synthesis until independent scientific gates pass. Prefer tests on existing local hardware; use included hosted allowance only after account owner verifies hard zero-overage enforcement. No additional hosted jobs were initiated for this infrastructure batch.

## Implemented in source (not all executed)

| Roadmap area | Implementation | Remaining verification or work |
| --- | --- | --- |
| Dependency lock and reproducibility | Observed wheel filename/version manifest, official metadata hash-lock generator, hash-enforced install when lock exists; pinned Nixpkgs and flake; native/font/runtime fingerprints | Generate and commit exact wheel hashes on a networked machine; evaluate Nix on target; font and numerical parity remain unverified |
| Recovery and deduplication | Shared atomic claims across hosted/local, create-only source-indexed result refs, exact-source reuse with recheck after claim, checkpoint API/mirroring/recovery, registry, backup tool | Real Git concurrency, restore drill and interrupted-shard inheritance; hosted hard cancellation before upload cannot be recovered |
| Efficiency | Targeted profiles, bounded matrix, local independent parallel shards and thread allocation, local content-addressed cache, CPU/wall/RSS and storage reporting, conditional apt setup | Benchmark representative task runtimes and calibrate budget estimates; integrate caching and proven early infeasibility only with independently valid algorithms; GPU tensor probe is not solver parity |
| Worker and build cache | Disabled-by-default NixOS worker module, direct Git polling, explicit credential handling, existing pinned Nixpkgs binary cache support | Owner installs on existing dedicated hardware; optional owner-controlled LAN cache; no external paid cache |
| Tests | Dependency-free contract suite, exact toy graph property/metamorphic/differential oracle, mutation and family-disjoint split tests, transport inventory checks, numerical parity tool | Full suite, real integration/fault tests, performance baselines, independent blinded holdout, actual solver restart equivalence |
| Research design | Hypothesis registry, versioned immutable protocols, prerequisite gates, separate qualification state, independent review requirements, prior failures and next actions | Actual independent observer and solver work; no human/production qualification or new alphabet yet |
| Analysis and provenance | Protocol-specific metrics, paired ablation and uncertainty schema, source-indexed lineage, historical failure ledger/search, AST import map, corpus provenance/license inventory | Actual new ablation runs, independent review of licensing gaps and held-out human evidence |
| Evidence and reporting | Verified artifact inventories, original ZIP recovery, source tags, alphabet/specimen links, worst-pair SVG, counterexample index, CLI comparison, storage audit, step summaries | Interactive local dashboard, full report integration and per-shard recovery |
| Security | Read-only compute, scoped claim/publish write, local push guard, secret patterns, OSV dependency review helper, environment allowlist, restricted worker guidance | Run guard and advisory review on real checkout; install hook; no claim of full sandbox/security |
| GitHub workflow | Issue template, reusable compute action, opt-in PR/hosted workflows, bounded tasks, summaries, four tracking issues | Private server rulesets/required checks and attestations unavailable without paid plan; never upgrade or publicize. Projects/milestone/config changes not exposed by connector; use issues and docs instead |
| Handoff | AGENTS, PROJECT_STATE, machine-readable state and status generator, history search and decision records 0001–0005 | Keep current after each research change |

## Verified during this batch

- Original hosted bootstrap 47673828530: plan and four core tasks passed; publication failed because a single downloaded artifact was flattened. Original artifact 15998530302 (3,835 bytes), SHA256 50a7b21ce80896c814e1ac264321154eda19b180c5cd61d1f618f894e4199482, preserved on recoveries/47673828530-1; all five original payload digests independently matched. Failed result ref preserved.
- Local isolated test used the exact transport source Git blob 090a59b5f367153794936b229954388c32c16e4a and reproduced runner inventory/caps. Original flat and named artifact layouts passed; payload tampering rejected. No scientific computation rerun.
- Hosted historical Python and packages matched; DejaVu and Liberation font bytes differed. No exact cross-backend rendering parity.
- New Python/Nix/workflow source is committed, not a claim of complete test execution.

## Open issues

- [#2 Verify zero-cost infrastructure end-to-end](https://github.com/Kommynct/orthography/issues/2)
- [#3 Complete Phase 110 independent observer and solver validation](https://github.com/Kommynct/orthography/issues/3)
- [#4 Owner-side free-only compute, backup and repository configuration](https://github.com/Kommynct/orthography/issues/4)
- [#5 Complete evidence dashboard and interrupted-shard recovery](https://github.com/Kommynct/orthography/issues/5)

Owner-side GitHub billing cannot be read or enforced by the repository connector. Keep hosted variables off until account-wide zero-overage policy is confirmed. Account billing is the hard limit; repository budget estimates are not a guarantee. See COMPUTE.md.
