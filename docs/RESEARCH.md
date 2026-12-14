# Research interface — on demand

Scientific admission: `ci/protocols/acceptance-v1.json` immutable; `ci/science.py`, `ci/research_state.json`, `ci/hypotheses.json`. New hypothesis stage/falsifier/required evidence; passing gate explicit independent review path. Job success ≠ admission, no relabeling stage/bypass. [PROJECT_STATE.md](../PROJECT_STATE.md) current, [CONTRACT.md](CONTRACT.md) standing. Phase197 permits existing authorized development while independent admission is blocked. Specialized canonical-skeleton workflows use their own exact fresh request protocols; the generic interface below is retained for applicable workflows.

## Request schema
`ci/experiment.json`, idle placeholder nonrunnable. Example (replace script with existing reviewed entry point):
```json
{"request_id":"phase110-graph-witness-v1","suite":"development","runtime":"stdlib","max_runner_minutes":20,"stage":"observer","hypothesis":"H110-graph","experiments":[{"id":"graph-witness","steps":[{"script":"phase110/test_graph.py","args":[],"timeout_seconds":120}]}]}
```
Unique ID, 1–180 runner minutes; 0–8 independent shards, 1–12 ordered steps, existing repository Python script phaseNNN/ or ci/, string args, bounded time; optional resume_capable:true per shard. Regression-only omit stage/hypothesis. Validate `python ci/run.py --validate-only`, exact source/request commit, separate explicit dispatch (COMPUTE.md). Outputs .ci-output/ or explicit output, no frozen edits. Never shard joint 36-way design.
Profiles: development+stdlib toy/nonqualifying; quick locked core smoke/collision/solver/path/attribution; observer adds structural/native; solver adds uncertainty/resume; synthesis/full all independent profiles, required once reviewed gates pass. Historical profiles not human evidence.

## Evidence / restart
ci/checkpoint.py save(payload_bytes,step,format_id), resume(format_id) → (header,payload) or None, yield_run saves/exit75. Full optimizer/geometry/duals/RNG/active set/schedule, audited JSON/NPZ no arbitrary pickle. First task of declared resumable shard only; exact original source/request/shard/task/format; independently verify restart and actual cross-runtime compatibility. Preserve lineage, no rejected seeds.
Metrics .ci-output/.../metrics.json list {candidate,metric,value finite,unit,direction higher|lower|diagnostic,versioned protocol,relative evidence}. Unique candidate/metric/protocol/unit; optional uncertainty {method,n,lower,upper,confidence,unit_of_analysis,scope}. Like protocol only, missing ≠ zero; no scalar overall fitness/human confidence from seeds. ci/ablation.py matched deltas, ci/witnesses.py and ci/report_pairs.py diagnostic pairs. Retain raw evidence, exact params, native chart/specimen/dimensions, worst identity/context.
Freeze protocol before scoring, phase report hypothesis/falsifier/tests/commands/seeds/source/run/residuals/timing/decision. `python ci/freeze.py PATH ...`; guard --base BASE. Replace current card, update index and exposure only as needed; no new handoffs. Issue #3 science, new issues only concrete defects.

## Retrieval
`python ci/history.py search 'QUERY' --limit 4`; index --path phaseNNN headings; dependencies phase109/attribution.py static import candidates (inspect dynamic). Connector `history/INDEX.md` routes exact files/line ranges. `python ci/status.py` compact, --full only required. Toy ci/fixture_contract.py not human evidence; independent families retained before fit.

[Previous full version](https://github.com/Kommynct/orthography/blob/f9668423934fcf162ad419739c45b952964c5405/docs/RESEARCH.md).
