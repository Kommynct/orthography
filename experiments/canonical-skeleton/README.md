# Canonical skeleton — isolated human-confusion observer

**No qualifying alphabet.** Preserve Phase186's stop, accepted inventory, independent reserves, negative fixtures and immutable acceptance protocol.

Read `AGENTS.md` → `PROJECT_STATE.md` → [active handoff](HANDOFF.md) → [human evidence audit](ONLINE_EVIDENCE_AUDIT_20261211.md).

## Collins directed-choice development

- [Original counts](evidence/development/collins_2024_confusions.csv): 11 readers ×9 targets ×9 choices, 15,840 presentations, 15,679 chosen responses, 8,732 wrong, 161 missing. Single exposed nonletter family; exact displayed pixels unavailable.
- `collins_observer.py`, `test_collins_observer.py`: original reader-held-out probabilities, calibration, tail retrieval, absolute errors and response-bias baselines.
- `collins_sensitivity.py`, `test_collins_sensitivity.py`: fixed 14-condition stroke/anchor/size/contrast/polarity stress grid, locked baseline calibrations, optic/bias decomposition and inspector gallery. Unverified 0.6-cm schematic stroke. Contrast/polarity normalization gives no human perceptual evidence.
- **Reusable candidate:** `geometry_observer.py` and `test_geometry_observer.py`. Identity-neutral arbitrary registered foreground-mask optical cosine similarity at 0.85/1.8/3.2px. Pose preserved, generic probability calculation provided. Collins-specific response priors must not transfer to unseen alphabets.
- [GitHub Actions success, 23 tests](https://github.com/Kommynct/orthography/actions/runs/48839292842); [full report](results/collins/collins-general-20261211-01/REPORT.md), [sensitivity report](results/collins/collins-general-20261211-01/SENSITIVITY.md), [machine-readable outputs](results/collins/collins-general-20261211-01/sensitivity.json), [gallery](results/collins/collins-general-20261211-01/sensitivity_figure.png), [SHA256 provenance](results/collins/collins-general-20261211-01/manifest.json). Archive commit `6fa512ae662ae7fa5951a95c019f17a87a986099`.
- Original optical baseline exact replay: full NLL 1.7207, wrong NLL 1.8617, directed top-10 90%; invariant skeleton 0%. Optical 90% within predefined reconstructions, skeleton highly unstable across widths. None independently validated outside Collins.

`.github/workflows/collins-observer.yml` runs only on a sole-file source-pinned update to `collins-run-request.json` with `[collins-run]`, public runners, bounded time, no ordinary-push allocation. Current request ID consumed; future runs require deliberate new pinned request and unique ID. No automatic model admission. Existing accepted glyphs and legacy engine similarity unchanged.
