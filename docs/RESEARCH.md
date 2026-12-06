# Research interface (on demand)

Permanent goals and exclusions: `AGENTS.md`. Current work: `PROJECT_STATE.md`. `ci/protocols/acceptance-v1.json` is immutable; use a new version only after independent review. `ci/research_state.json` and `ci/hypotheses.json` are machine admission state. New hypotheses declare stage, falsification conditions and required evidence. Passing gate requires explicit independent review path. No successful job automatically advances a gate. Keep machine state and short handoff synchronized. Never relabel synthesis as observer or relax gates to obtain a candidate.

## Request schema

`ci/experiment.json` (example only; replace script with actual new entry point):

```json
{
  "request_id": "phase110-graph-witness-v1",
  "suite": "development",
  "runtime": "stdlib",
  "max_runner_minutes": 20,
  "stage": "observer",
  "hypothesis": "H110-graph",
  "experiments": [{"id": "graph-witness", "steps": [{"script": "phase110/test_graph.py", "args": [], "timeout_seconds": 120}]}]
}
```

Unique readable request ID, 1–180 reserved runner minutes, 0–8 independent shards, 1–12 ordered steps per shard, existing Python entry point under `phaseNNN/` or `ci/`, string args and bounded timeout. Optional `resume_capable: true` on a shard. Regression-only requests omit stage/hypothesis. `idle` is reserved; cannot execute. Validate draft with `python ci/run.py --validate-only`. Commit source and request, separately choose dispatch per [compute commands](COMPUTE.md). New tasks write `.ci-output/` or explicit output path; no edits to frozen files. Split only independent work (seeds/configurations/partitions), never split the joint 36-identity construction.

| Profile | Use |
| --- | --- |
| `development` + `stdlib` | Toy oracles, witnesses, cheap nonqualifying development |
| `quick` (locked default) | Core smoke/collision/solver/path/attribution assertions |
| `observer` | Quick + structural/native correspondence |
| `solver` | Quick + uncertainty envelope and native resume |
| `synthesis` / `full` | All independent profiles; required for synthesis/qualification once gates pass |

Full historical profiles are not human reading evidence. Use targeted tests while developing, full independent profile before advancing candidate. Never substitute a cheaper developmental result for acceptance.

## Evidence and checkpoints

New long solvers use `ci/checkpoint.py` from committed source: `save(payload_bytes, step, format_id)`, `resume(format_id)` -> `(header,payload)` or `None`, `yield_run(...)` saves and exits 75. Full optimizer, geometry, duals, RNG, active set and schedule state; JSON/NPZ or audited serialization, no arbitrary pickle. First task only in declared resumable shard. Identity binds original source/request/shard/task and format. Compatible unfinished checkpoint only; independently verify restart equivalence and actual cross-runtime state compatibility. Completed rejected geometry is not a seed. Preserve original manifests and record inherited lineage.

Emit `.ci-output/.../metrics.json` list: `candidate`, `metric`, finite `value`, `unit`, `direction` (`higher`, `lower`, `diagnostic`), versioned `protocol`, relative `evidence` file. Unique candidate/metric/protocol/unit keys. Optional uncertainty: `method`, `n`, `lower`, `upper`, `confidence`, `unit_of_analysis`, `scope`. Compare like protocols only; missing evidence not zero. No scalar overall fitness; no human confidence claim from repeated seeds. `ci/ablation.py` matched run deltas and conditional intervals; `ci/witnesses.py`/`ci/report_pairs.py` stored diagnostic pairs, not human rates. Raw evidence, exact parameters, native chart/specimen, actual dimensions and worst identity/context always retained.

## Targeted retrieval

`python ci/history.py search 'QUERY'` gives ranked limited excerpts with paths/lines; `index` gives report map; `index --path phase109` headings; `dependencies phase109/attribution.py` static candidates (dynamic imports require source inspection). `python ci/status.py --full` only when details needed. Read `history/LESSONS.md` selectively, not every historical report. `ci/fixture_contract.py` exact toy graph oracle and source-disjoint split checks are test scaffolding only; new blinded families must be independently retained before fitting actual observers.

## Close a research step

Add new phase report with hypothesis, falsifier, independent tests, exact commands/seeds, run/source refs, per-identity/context residuals, actual timings, decision and next action. Freeze explicit reviewed regression inputs via `python ci/freeze.py PATH ...`; `ci/guard.py --base BASE` checks history/protocol/frozen manifest. Keep `PROJECT_STATE.md` short, update machine state only with independent evidence. Use issue #3 for current research; create issues for concrete new defects, not routine steps. Do not redo generic infrastructure. Historical handoffs and decisions remain evidence, not active plans.
