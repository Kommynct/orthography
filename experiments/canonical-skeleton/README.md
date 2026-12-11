# Canonical skeleton — isolated human-confusion observer

**No qualified human observer, approved alphabet, or synthesis authorization.** Root startup: `AGENTS.md` → `PROJECT_STATE.md` → [active handoff](HANDOFF.md), then [evidence audit](ONLINE_EVIDENCE_AUDIT_20261211.md).

## Reproducible development (all exposed)

- [Collins 2024 human counts](evidence/development/collins_2024_confusions.csv): 11 readers ×9×9 circles/radial lines, 15,840 presentations, 8,732 wrong selections/161 omissions, no original deployed raster.
- `collins_observer.py` + `test_collins_observer.py`: per-reader directed probability/error, lapse and response-bias baselines.
- `collins_sensitivity.py` + `test_collins_sensitivity.py`: 14 fixed reconstruction perturbations with baseline calibration held fixed, no post-hoc source-render selection.
- `geometry_observer.py` + `test_geometry_observer.py`: **unqualified** label-independent, registered-pixel pose-aware multiscale optical comparator and chosen-identity distribution. Collins trained parameters not universally transferable.
- **New frozen independent adapter:** [INDEPENDENT_PRESCORE_V1.json](INDEPENDENT_PRESCORE_V1.json), `independent_prescore.py`, `test_independent_prescore.py`. Only reads named original grayscale PNG source images with SHA256, source ID/provenance/viewing geometry; produces outcome-blind immutable probabilities and file hashes. Evaluation later requires a prior committed byte-identical prescore plus actual participant-target-opportunity and all chosen-rival cells. Stores reader-level uncertainty, omissions, directed top-10 and absolute error diagnostics, but **never automatic human qualification**.

[Final 36-test public Actions success](https://github.com/Kommynct/orthography/actions/runs/48841143032), [compact Collins report](results/collins/collins-freeze-verified-20261211/REPORT.md), [nuisance report](results/collins/collins-freeze-verified-20261211/SENSITIVITY.md), [hash manifest](results/collins/collins-freeze-verified-20261211/manifest.json). All baselines, accepted inventory, freeze contracts, independent reserves and original `engine.similarity` preserved.

The `.github/workflows/collins-observer.yml` is inert on ordinary commits and runs only with explicit source-pinned `[collins-run]` request. No synthetic fixture can count as human evidence. The blocker is still verified independent unfamiliar-alphabet visual human target→chosen identity data.
