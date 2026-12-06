# Phase 104 continuation

Read this file and `phase104/REPORT.md` first. Older phase reports and the older root START_HERE/RUN files are historical instructions and reproduction context. Latest user direction remains: overhaul similarity prevention and joint construction before another alphabet.

## Current result

No new alphabet. The latest four-identity native fixture is `phase104/restored/native_checkpoint.npz`. Its maximum positive residual is 0.014925579995630267; two three-identity family constraints still fail. Every individual pair and optical constraint passes this experimental fixture policy. Strict comparison against the original seed-102 fixture accepts the improvement, but complete feasibility and alphabet release remain false.

The full bundle includes the Phase99 base and Phases100–104. No earlier archive overlay is required. All 108 historical Python source files remain unchanged. Previous glyphs are rejected examples or audit fixtures, never new production seeds. The four unlabeled native test identities are also regression fixtures, not production seeds.

## Active code and evidence

- `phase104/restore_joint.py`: live parameter probes, lexicographic LP, measured-direction fallback, full batch checks, separate working/eligible states, atomic continuation checkpoints.
- `phase104/fast_native.py`: exact cached evaluator; original uncached evaluator remains `phase102/native_solver.py`.
- `phase104/observer_registration.py`: corrected unequal-area merge/split lineage for the cycle diagnostic. Not a validated perceptual release gate.
- `phase104/policy_guard.py`: rejects rival-load policies redundant under their own pair caps. Existing fixture thresholds are retained only for controlled comparison.
- `phase104/model_audit.md`: precise five-pixel perturbation → short-path witness birth → false local-model prediction trace.
- `phase104/native_recheck.json`: independent uncached replay and 65-versus-129 curve-sample validation.
- `phase104/solver_regression.json`: interruption/restart, LP, mask, state-retention and checkpoint corruption tests.

## Resume or reproduce

Dependencies and observed runtime versions are in `phase104/environment.json` and `phase104/requirements.txt`. Use a suitable Nix environment when available, otherwise an isolated environment. CPU PyTorch build is required by the pinned requirements. No font binaries are bundled; observer controls require exact DejaVu Sans Mono, Liberation Mono and Noto Sans Mono families.

Run from archive root. Native checkpoints guard source hashes, policy and runtime; a different runtime must not be described as exact continuation.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/validate_native.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/restore_joint.py --resume phase104/restored/native_checkpoint.npz --output phase104/continued --rounds 4 --progress
```

When source/runtime changes prevent exact resume, `--import-state` permits an explicitly new trajectory after residual verification. That is state import, not exact stochastic replay. Preserve an existing eligible state with `--eligible-state` when importing an older experimental checkpoint. The native regression fixtures under `phase104/native/` and `phase104/linear_only/` are required by the retained-state tests.

## Remaining work before another alphabet

1. Resolve original branch provenance and significant unmatched structure across blur. Corrected hole lineage does not solve general path identity or common-cause perception. Legacy short-path normalization still has a hard discontinuity; the solver now handles measured failures instead of trusting its local prediction.
2. Establish a defensible, nonredundant whole-set policy. The fixture load cap is mathematically ineffective after pair caps pass, for four and 36 identities. Do not lower a threshold just to report feasibility. Existing conventional-control percentiles are diagnostics, not human calibration.
3. Resolve native family constraints and then test unrestricted topology/geometry construction, graph growth and filled regions. Current native fixture has five latent vertices per identity and gate-flip trials at fixed geometry; it does not validate the complete proposed generator.
4. Before production synthesis, start 36 unfinished graphs from empty geometry with coupled constraints from the first construction step. No fixed glyph bank or reuse of prior designs. Joint optimization permits zero updates in some identities; every transaction must still be judged against the whole set.
5. Preserve independent optical/lexical audits and deliverable geometry checks. Curve resampling is not certified cubic export, and no synthetic metric demonstrates learned reading fluency.

The research comparison remains in `phase96/REPORT.md`. Neither the current skeletal descriptors nor this optimizer implements a Bayesian common-cause model. Avoid claiming otherwise.
