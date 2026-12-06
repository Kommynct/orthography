# Digital orthography research

**Scientific checkpoint: Phase 109. No production alphabet qualifies.** The initial Git commit preserves the complete 952-file Phase 109 archive byte-for-byte, including historical code, regressions, corpora and rejected programs. The infrastructure commits change no scientific baselines. Keep this repository private: user-provided corpus redistribution terms have not been independently verified. No font binaries are bundled.

## Continue from any chat

Read `AGENTS.md`, `PROJECT_STATE.md`, the active phase continuation and report. `START_HERE.md` and `RUN.md` are historical specifications, not an instruction to rerun obsolete generators. The scientific objective is learned English reading fluency first, density second. All 36 base identities must be constructed jointly from empty geometry. No previous alphabet may seed a new generation.

1. Review the latest run via the private repository's Actions tab and its `results/<run-key>/results/README.md`. Verify source commit, request, logs, metrics protocol and actual rendered chart before making scientific claims.
2. Open an issue for each reproducible failure or substantive experiment. Add a new phase directory and independent regression fixtures. Do not overwrite archived evidence. Record decisions under `docs/decisions/`.
3. Select a regression profile and commit a new `ci/experiment.json` request with the code. Heavy compute starts only on a changed request on `main` or explicit dispatch. Code-only and documentation changes do not schedule synthesis. See [research operations](docs/RESEARCH.md).
4. Record verified outcomes and blockers in `PROJECT_STATE.md` and the new phase report. Never treat a successful job or a proxy improvement as release qualification.

## Execution choices

| Backend | Entry point |
|---|---|
| GitHub-hosted CPU | Default for explicit committed requests; included allowance only |
| Dedicated self-hosted Linux | `ORTHOGRAPHY_BACKEND=self-hosted`; label `orthography`; set `ORTHOGRAPHY_PYTHON` |
| Local / offline CPU or other approved machine | Fallback; set `ORTHOGRAPHY_BACKEND=local` to suppress hosted work; `nix-shell --run 'python ci/local.py --publish --reuse'` |

A local run can omit `--publish` and `--reuse` if disconnected. It preserves all evidence under `.ci-work/`. Publication can be done later without rerunning the experiment. A dedicated trusted checkout can run `ci/worker.py` on demand or via a user-installed timer. Do not expose personal credentials to research code or run untrusted PR code on a self-hosted machine.

The dependency closure for hosted Python is version-pinned; native libraries and font hashes are recorded. `shell.nix` pins a verified Nixpkgs release for a separate reproducible Nix runtime. It is not a claim of bitwise parity with the historical environment. Nix evaluation and hosted execution must be checked on the target machine. See [quota and backend setup](docs/COMPUTE.md).

## Evidence and safety

`ci/run.py` executes a committed archive in an isolated scratch directory. Regression profiles: `quick`, `observer`, `solver`, `synthesis` (alias `full`). Independent shards can run in parallel; a failed regression prevents experiments. Each task has a bounded timeout; all outcomes have explicit provenance. Old test scripts that inspect stored evidence are identified separately from freshly recomputed assertions. No results are promoted automatically.

`ci/publish.py` checks the complete shard inventory and publishes a new immutable Git branch and source-indexed tag (`research/<source-sha>/<run-key>`). Git deduplicates identical file blobs. Artifact uploads are short-lived transport, not the permanent store. Reports include actual charts/specimens, logs, verified evidence and protocol-specific metrics. `ci/registry.py` discovers, exports, compares and explicitly reuses verified results. No reuse is reported as a new run. Checkpoint import is restricted to the same source, request, shard and task; generators must implement the checkpoint API. Historical generators do not acquire exact resume by magic.

Repository is private and restored. Hosted bootstrap core assertions passed; original publication failed and the exact artifact was recovered. No paid GitHub usage is permitted. Read [setup and compute budget](docs/COMPUTE.md) before enabling hosted jobs.

### Offline evidence dashboard

Export one or more result refs with ci/registry.py, then run `python ci/dashboard.py EXPORT_A/results EXPORT_B/results --out evidence.html`. Open locally. It verifies shard hashes and stored metrics, distinguishes fresh/inherited/incomplete evidence, and provides filterable protocol-specific measurements with raw evidence links. No external assets or web hosting.
