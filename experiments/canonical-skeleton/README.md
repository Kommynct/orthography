# Canonical skeleton — isolated human-confusion observer

**No qualified human observer, approved alphabet, or synthesis authorization.** Root startup: `AGENTS.md` → `PROJECT_STATE.md` → [active handoff](HANDOFF.md), then [evidence audit](ONLINE_EVIDENCE_AUDIT_20261211.md).

## Reproducible development (all exposed)

- [Collins 2024 human counts](evidence/development/collins_2024_confusions.csv): 11 readers ×9×9 circles/radial lines, 15,840 presentations, 8,732 wrong selections/161 omissions, no original deployed raster.
- `collins_observer.py` + `test_collins_observer.py`: per-reader directed probability/error, lapse and response-bias baselines.
- `collins_sensitivity.py` + `test_collins_sensitivity.py`: 14 fixed reconstruction perturbations with baseline calibration held fixed, no post-hoc source-render selection.
- `geometry_observer.py` + `test_geometry_observer.py`: **unqualified** label-independent, registered-pixel pose-aware multiscale optical comparator and chosen-identity distribution. Collins trained parameters not universally transferable.
- **New frozen independent adapter:** [INDEPENDENT_PRESCORE_V1.json](INDEPENDENT_PRESCORE_V1.json), `independent_prescore.py`, `test_independent_prescore.py`. Only reads named original grayscale PNG source images with SHA256, source ID/provenance/viewing geometry; produces outcome-blind immutable probabilities and file hashes. Evaluation later requires a prior committed byte-identical prescore plus actual participant-target-opportunity and all chosen-rival cells. Stores reader-level uncertainty, omissions, directed top-10 and absolute error diagnostics, but **never automatic human qualification**.

[Final 36-test public Actions success](https://github.com/Kommynct/orthography/actions/runs/48841143032), [compact Collins report](results/collins/collins-freeze-verified-20261211/REPORT.md), [nuisance report](results/collins/collins-freeze-verified-20261211/SENSITIVITY.md), [hash manifest](results/collins/collins-freeze-verified-20261211/manifest.json). All baselines, accepted inventory, freeze contracts, independent reserves and original `engine.similarity` preserved.

## Auckland ten-pictogram transfer diagnostic (exposed, unqualified)

[Original source SVGs](https://github.com/dakinlab/OpenOptotypes/tree/6ac435c63893ddb6706ec08dfdc1a6bf381a8d39/TheAucklandOptotypes_TAO/svg-stroke), upstream source hashes in [TAO_EXPOSED_SOURCE.json](TAO_EXPOSED_SOURCE.json), [probe code](tao_exposed_probe.py), [tests](test_tao_exposed_probe.py), and explicit [public Actions run](https://github.com/Kommynct/orthography/actions/runs/48843751179) (**12 tests passed**). [Source-only report](results/tao-exposed/tao-realvectors-20261211-03/REPORT.md) and [full model matrices](results/tao-exposed/tao-realvectors-20261211-03/results.json). CC BY-NC-SA 4.0, glyphs not redistributed.

Auckland publication reports **rounded pooled target→chosen** human probabilities, but the exact displayed pixels, raw opportunity counts and reader-level choices were not verified. Frozen Collins model's predicted wrong-identity mass on the original ten vectors is **99.04–99.81% uniform lapse**, with largest wrong rival share only **11.49%** vs equal-rival **11.11%**. Hence stable top-ten ranks across 64/128/256px do not establish useful transfer. No human outcomes were scored or used to recalibrate.

The `.github/workflows/tao-exposed-probe.yml` is also inert except on explicit source-pinned `[tao-run]` request.

The `.github/workflows/collins-observer.yml` is inert on ordinary commits and runs only with explicit source-pinned `[collins-run]` request. No synthetic fixture can count as human evidence. The blocker is still verified independent unfamiliar-alphabet visual human target→chosen identity data.

### Factorized v2 exposed development (2026-12-11)

[Completed 11-test hosted CI](https://github.com/Kommynct/orthography/actions/runs/48845704968); [archived model comparisons + transfer failure analysis](results/factorized-v2/exposed-collins-auckland-20261211/REPORT.md). Collins LOOR human results and Auckland source-only projections are **exposed, not independent human qualification**. Frozen optical observer, prescore gates, protected reserves and synthesis halt unchanged.

### Geometric response attraction v3: rejected exposed hypothesis

[20-test hosted CI](https://github.com/Kommynct/orthography/actions/runs/48848074423), [predeclared development protocol](EXPOSED_GEOMETRIC_V3_PROTOCOL.md), [archived report/results](results/factorized-v3/collins-geometric-attraction-20261211/REPORT.md). Source-agnostic geometric response affinity reduces Collins NLL but worsens severe-tail recall and asymmetry; **predeclared advancement FAILS**. No independent family scored, no observer gate passed and synthesis remains halted.
