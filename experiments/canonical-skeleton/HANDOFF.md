# Next — Collins directed human confusion

Branch `experiment/canonical-skeleton-local-v1`. Read `AGENTS.md`, `PROJECT_STATE.md`, this handoff, [evidence audit](ONLINE_EVIDENCE_AUDIT_20261211.md). Source ledger: `history/DATA.md`. **Phase186 stop unchanged:** no synthesis, acceptance changes, reserve access, accepted glyph edits, paid/private compute, outreach.

## Completed exposed development

- `collins_observer.py`, `test_collins_observer.py` (9 passed), bounded explicit `collins-run-request.json` and public workflow. [Successful Actions 48837934989](https://github.com/Kommynct/orthography/actions/runs/48837934989). Archive commit `a42eeb2f8f40e1501d27b7c50cbc5d0ebb8fd174`. [Report](results/collins/collins-dev-20261211-04/REPORT.md), [JSON](results/collins/collins-dev-20261211-04/report.json), [probabilities](results/collins/collins-dev-20261211-04/predictions.csv), [hashes](results/collins/collins-dev-20261211-04/manifest.json), [schematic chart](results/collins/collins-dev-20261211-04/approximate_stimuli.svg).
- CSV SHA256 `fccbaff571899f0c0c1685c71db0b171299034ef50bb08421b71b4183f4117ab`: 11 readers ×9 targets ×9 choices =891 cells; 15,840 opportunities, 15,679 responses, 6,947 correct, 8,732 wrong, 161 omissions. No imputation.
- Nine shapes: circle radii 2.4/2.8/3.2 cm, line orientation 35/45/55°, 5.7-cm line. **0.6-cm diagnostic stroke is unverified**; actual deployment pixels unknown. Chart visually inspected. Do not assert original parity.
- Leave-one-reader-out in SAME exposed family. Full NLL / conditional wrong NLL / directed top-10 recall: physical-parameter baseline **1.7049/1.8213/.50** (nontransferable); anchored optical **1.7207/1.8617/.90**; pose skeleton **1.7469/1.8933/.20**; identity+bias **1.8297/2.0262/.20**; original invariant **2.0267/2.3372/.00**; uniform **2.1972/2.0794/.10**. O1S2→O2S2 observed 476, reverse 202; optical 434.61/264; invariant 77.43/77.42. Fits learned on other ten readers per fold; directional tails, absolute risk, reader dispersion/bootstrap and omitted answers reported.
- Original `engine.similarity` unchanged. Failed attempts preserved in Actions 48837469252 (pre-install import), 48837569460 (thin-line loss), 48837755203 (hard visibility cutoff); resolved without fitting geometry to confusion outcomes. **No human-qualified observer.**

## Next

1. Test stroke width, anchor, contrast, polarity and display-size sensitivity, with fixed nuisance grid and no outcome-based favorable-render selection.
2. Freeze transferable pose-aware observer plus source-/reader-disjoint protocol **before** testing truly unseen glyph family.
3. Need independent unfamiliar-letter target→chosen multiclass archive with exact original glyph pixels and disjoint readers. Verify direct downloadable public URL; if blocked, stop and give URL to user. No researcher contact or generator restart.

Replace this handoff on substantive progress; no new history files.
