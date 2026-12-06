# Digital orthography research

**Scientific checkpoint: Phase 109. No production alphabet qualifies.** The initial Git commit preserves the complete 952-file Phase 109 archive byte-for-byte, including historical code, regressions, corpora and rejected programs. The infrastructure commits change no scientific baselines. Keep this repository private: user-provided corpus redistribution terms have not been independently verified. No font binaries are bundled.

## Continue from any chat

Read `AGENTS.md`, `PROJECT_STATE.md`, the active phase continuation and report. `START_HERE.md` and `RUN.md` are historical specifications, not an instruction to rerun obsolete generators. The scientific objective is learned English reading fluency first, density second. All 36 base identities must be constructed jointly from empty geometry. No previous alphabet may seed a new generation.

1. Review the latest durable result ref, including non-Actions runs, via the registry and its `results/<run-key>/results/README.md`. Verify source commit, request, logs, metrics protocol and actual rendered chart before making scientific claims.
2. Open an issue for each reproducible failure or substantive experiment. Add a new phase directory and independent regression fixtures. Do not overwrite archived evidence. Record decisions under `docs/decisions/`.
3. Select a regression profile and commit a new `ci/experiment.json` request with the code. The request alone never starts Actions. Prefer temporary ChatGPT compute for inexpensive work; create a matching hosted marker with `python ci/dispatch.py write hosted` and commit it together with the request only when hosted execution is beneficial, or explicitly dispatch the exact source. Code-only and documentation changes do not schedule synthesis. See [research operations](docs/RESEARCH.md).
4. Record verified outcomes and blockers in `PROJECT_STATE.md` and the new phase report. Never treat a successful job or a proxy improvement as release qualification.

## Execution choices

| Backend | Entry point |
|---|---|
| Temporary ChatGPT compute | Preferred for small checks and fallback when hosted allowance is constrained; `python ci/local.py --backend chatgpt --publish --reuse` if authorized Git access is available |
| Ubuntu Slim | Explicit hosted stdlib development, planning and publication; included allowance only |
| Ubuntu x64 | Explicit locked scientific jobs requiring the full runtime |
| Dedicated owner worker / self-hosted | Optional last resort, only at owner's request; separate dispatch marker for local worker |

Direct Git and the connector are distinct access paths. If direct Git is unavailable, obtain the exact verified source bundle and coordinate the run through authorized access; retain verified output bytes for publication. Never require a dedicated computer, Nix installation, payment method or paid upgrade to continue ordinary research. Results and checkpoints must leave temporary execution environments before they disappear.

Hosted dependencies are hash-locked; native libraries and font hashes are recorded. The optional pinned Nix environment is independent and not a claim of historical parity. See [compute policy and recovery](docs/COMPUTE.md).

## Evidence and safety

`ci/run.py` executes a committed archive in an isolated scratch directory. Regression profiles: `development` (stdlib, nonqualifying), `quick`, `observer`, `solver`, `synthesis` (alias `full`). Independent shards can run in parallel; a failed regression prevents experiments. Each task has a bounded timeout; all outcomes have explicit provenance. Old test scripts that inspect stored evidence are identified separately from freshly recomputed assertions. No results are promoted automatically.

`ci/publish.py` checks the complete shard inventory and publishes a new immutable Git branch and source-indexed tag (`research/<source-sha>/<run-key>`) through direct Git. The authorized connector can instead publish an exact result tree to `evidence/<source-sha>/<run-key>`. Both are discoverable by the registry. Git deduplicates identical file blobs. Artifact uploads are short-lived transport, not the permanent store. Reports include actual charts/specimens, logs, verified evidence and protocol-specific metrics. `ci/registry.py` discovers, exports, compares and explicitly reuses verified results. No reuse is reported as a new run. Checkpoint import is restricted to the same source, request, shard and task; generators must implement the checkpoint API. Historical generators do not acquire exact resume by magic.

Repository is private and restored. Hosted bootstrap core assertions passed; original publication failed and the exact artifact was recovered. No paid GitHub usage is permitted. Read [compute policy](docs/COMPUTE.md) before submitting a hosted request.

### Offline evidence dashboard

Export one or more result refs with ci/registry.py, then run `python ci/dashboard.py EXPORT_A/results EXPORT_B/results --out evidence.html`. Open locally. It verifies shard hashes and stored metrics, distinguishes fresh/inherited/incomplete evidence, and provides filterable protocol-specific measurements with raw evidence links. No external assets or web hosting.
