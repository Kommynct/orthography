# Canonical skeleton — isolated observer development

**Status:** Collins (2024) human directed choices evaluated as exposed **single-family development**, not independent glyph qualification. No approved new alphabet or active synthesis.

Read `AGENTS.md` and `PROJECT_STATE.md`, then [active handoff](HANDOFF.md) and [evidence audit](ONLINE_EVIDENCE_AUDIT_20261211.md). All original requirements, independent reserves, and acceptance gates remain intact.

## Reproduce Collins benchmark

- Source: [11 readers × 9 target × 9 chosen identity counts](evidence/development/collins_2024_confusions.csv), unchanged; 15,840 presentations, 15,679 selected responses, 161 omissions.
- Implementation: `collins_observer.py`, `test_collins_observer.py`. Seven multiclass models, leave-one-reader-out fits, response priors, lapse, optical/pixel/skeleton distances, actual wrong-identity ranking, asymmetry, absolute opportunity risk, reader-level dispersion, bootstrap deltas.
- [Validated GitHub Actions run](https://github.com/Kommynct/orthography/actions/runs/48837934989), nine tests passed. [Compact report](results/collins/collins-dev-20261211-04/REPORT.md) · [Figure](results/collins/collins-dev-20261211-04/approximate_stimuli.svg) · [Numerical evidence](results/collins/collins-dev-20261211-04/report.json) · [Hash manifest](results/collins/collins-dev-20261211-04/manifest.json).
- `.github/workflows/collins-observer.yml` starts only on an intentional sole-file `collins-run-request.json` update with `[collins-run]` and exact source-parent pin. Current request is consumed and cannot rerun against the same output ID. Never start on ordinary pushes.
- **Caveat:** published dimensions do not include exact deployed pixels; rendering uses an *illustrative* 0.6-cm stroke and other uncertain display assumptions. Original canonical geometry extractor unchanged. Orientation-preserving image similarity improved exposed directed top-ten recall (0.90 vs 0.00 invariant), but no source-family generalization is established.

The existing `engine.py`, `skeleton_geometry.py`, `perceptual_analysis.py`, baseline SVGs, native negative fixtures, independent reserves, and Phase186 stopping rule are unchanged. The older `cloud_runner.py` archive retains historical provisional skeleton diagnostics, not evidence of a human-qualified optimizer.
