# Current research state — start here

**Phase 109 rejected; Phase 110 observer development next. No qualified alphabet. Infrastructure complete.** `ci/experiment.json` is idle, not a pending job. Read no older handoff by default.

## Next action

Implement coherent, subdivision-tolerant native graph/attachment correspondence and independently test specificity. Use a new `phase110/` directory. First inspect `phase109/attribution.py`, `phase108/coherent.py`, `phase107/native_graph.py`, and relevant tests in `phase108/test_correspondence.py`. Read `phase109/REPORT.md` only for the detailed evidence or reproduction commands. Start with cheap exact toy/adversarial tests; use disjoint held-out families and conventional controls before accepting a new observer. Do not tune thresholds against rejected glyphs alone. `ci/hypotheses.json` contains H110-graph, H110-attenuation, H110-integration and blocked H110-synthesis with falsification conditions. Focus on the first unresolved hypothesis; no new alphabet generation until observer and solver gates pass.

Then develop directional partial-ink attenuation and positional/rendering uncertainty, including robust distinguishing information that does not depend on fragile marks. Integrate validated independent constraints during simultaneous construction and hardening, not just final audit. Verify native/export consistency and complete solver restart state. Keep per-identity/context hard feasibility; no averaged concealment. Use small independent exact oracles before expensive runs.

## What we already know (avoid repeating)

- All 109001–109003 jointly generated previews rejected. 109003: 21 dominant-component errors, 66 components, 1 counter, repeated disconnected marks; aligned optical margin 0.08840083 is misleading. 15/630 whole-outline flags despite visually obvious repetition. Crisp forward coverage reduced mismatch but did not establish feasibility. Fixed 5/6-node capacity and triangular faces were experimental limitations, not design requirements.
- Phase 109 mass-conserving part attribution: 5,670 pairs, 99/630 union flags for 109003, 90 missed by whole-outline observer. Specificity inadequate against conventional controls; chain subdivisions, attachment and scale can break one-to-one matching. Local part alignment is not coherent whole-glyph confusion. No observer promoted to acceptance.
- Earlier banks, fixed families, evolutionary search, silhouette/optical/lexical-only objectives and generic shape trials repeatedly failed. No justified universal width, threshold, CER-to-WPM model or human-superiority result. Use the causal ledger only to answer targeted questions: `python ci/history.py search 'QUERY'`. Frozen old handoffs are historical, not instructions.
- Keep Phase 104 comparison baseline `phase104/restored/native_checkpoint.npz`, full-condition replay `phase106/native/checkpoint.npz`, and Phase 108 ineligible working state `phase108/native/checkpoint.npz` unchanged. They are not seeds.

## Direct path map

| Need | Open |
|---|---|
| Current gate, next hypothesis | `ci/research_state.json`, relevant record in `ci/hypotheses.json`; `python ci/status.py` for compact status |
| Acceptance | `ci/protocols/acceptance-v1.json`; `ci/science.py` validates admission only |
| New graph/attachment observer | `phase109/attribution.py`, `phase108/coherent.py`, `phase107/native_graph.py`, `phase107/family_witness.py`, `phase108/test_correspondence.py` |
| Solver/geometry | `phase104/restore_joint.py`, `phase104/solver_regression.py`, `phase108/scenario_solver.py`, `phase109/crisp.py` (rejected proposal only) |
| Rendering/uncertainty | `phase106/polygon_coverage.py`, `phase106/envelope.py`, `phase109/audit.py`, `phase107/outline_controls.py` |
| Regression witnesses | `phase109/10900{1,2,3}/`, `phase109/attribution/`, `ci/phase109_checks.py`, `ci/fixture_contract.py` (toy graph oracle only) |
| Optical, context, lexical | `orthography_phase85/{physical85,context85,edits85}.py`; 37^3 all-rival contexts and separate 10^3 digit contexts, natural weighted text separately |
| Corpus | `orthography_phase24/{corpus,numeric_corpus}/README.md` and `tokens.tsv.gz`; `ci/corpus_provenance.json`. No cross-token/case order or invented numeric prevalence; licensing incomplete |
| Detailed prior failures | `history/LESSONS.md`, retained phase reports (search selectively) |
| Execute/recover/publish | `docs/COMPUTE.md`; `docs/RESEARCH.md` for request, checkpoint and metric schemas |

Specimen (always include a labeled 36-base chart too):

```text
quick nymph bugs vex fjord waltz
QUICK NYMPH BUGS VEX FJORD WALTZ
0123456789
```

## Infrastructure disposition

Verified hosted compact/matrix, ChatGPT connector-only execution and exact source transfer, shared concurrent claims, cross-backend recovery with completed shards inherited, exact historical font/native/raster/solver parity. Evidence: `docs/INFRASTRUCTURE.md`; raw parity `ci/verification/runtime-parity-6af330b.zip`. No new scientific evidence. No owner-side setup or paid GitHub usage. Issue #3 is the research task; #2/#5 closed, #4 not planned. New methods require their own independent parity and restart checks; hard hosted cancellation before upload remains unrecoverable. Do not rerun infrastructure or parity just because a new chat starts.
