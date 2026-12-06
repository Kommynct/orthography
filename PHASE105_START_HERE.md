# Phase 105 continuation

Read this file and `phase105/REPORT.md` first. Earlier START_HERE/RUN files and phase reports are historical. Current user direction remains: overhaul similarity prevention and joint construction before another alphabet.

## Current decision

No new alphabet. Phase105 fixes demonstrated path-ancestry errors and adds independent observed-evidence handling. The nominal solver improves its original raster score, but the nine-condition sampling envelope worsens. `phase105/sampling_guard_validation.json` rejects replacement of the Phase104 comparison baseline. Both states are infeasible and unqualified.

- Comparison baseline: `phase104/restored/native_checkpoint.npz`; nominal maximum 0.014925579995630267, finite-condition envelope maximum 0.1357912224976041.
- Rejected nominal experiment: `phase105/native_poll/native_checkpoint.npz`; nominal maximum 0.01059958736605382, envelope maximum 0.1468020136021122.
- All three positive envelope constraints regress, including an individual shared-path pair. Lower nominal maximum is not overall progress.

The archive is self-contained through Phase105. Prior alphabets and all four native test identities are fixtures, never production seeds. None of the earlier source files is changed.

## New implementation

- `phase105/registered_paths.py`: coordinate-bearing original-edge correspondence, explicit unsupported observations, separate retained/observed channels, no short-path eligibility cutoff, exact pair-search pruning.
- `phase105/path_evidence.py`: requires both evidence channels, preserves unknown provenance, prevents retained-score dilution from compensating for observed collisions.
- `phase105/raster_stability.py`: fixed-geometry rendering audit across nine integration/phase conditions; evaluates all 115 fixture constraints per condition.
- `phase105/sampling_guard.py`: external complete-protocol transaction check. Not integrated into the nominal optimizer and not a production release gate.
- `phase105/native_poll.py`: dense joint direct polling with exact resumable state. Its saved nominal result fails the external envelope guard.
- `phase105/run.py`: public launcher preserving failure status with one-line stderr.

## Evidence worth reading

`phase105/REGISTERED_PATHS.md` explains the new correspondence. `path_registration_review.md` documents 31,912 retained-path checks, 28 exact pruning comparisons, and a decoration-dilution counterexample. `registered_paths_validation.json` and its NPZ cover all 4,410 pairs from four rejected banks and three conventional controls. These unlabeled score distributions are characterization, not human calibration.

`phase105/solver_notes.md` traces LP prediction failure, joint polling, nominal continuation and sampling rejection. `sampling_guard_validation.json` is the final candidate decision; `sampling_guard_tests.json` checks incomplete evidence and incompatible protocol rejection.

## Continue from the actual blocker

1. Original binary skeletons and path signatures remain sensitive to numerical sampling even at zero blur. Fix or explicitly bound that instability before treating registered-path scores as reliable optimization evidence.
2. Include the declared finite rendering conditions inside whole-set proposal evaluation and acceptance. Preserve complete condition-level witnesses. No more nominal-only promotion.
3. Keep observed-path, whole-shape, cycle and full-gray optical evidence independent. No retained-only acceptance and no treating missing evidence as separation.
4. Distinguish dense pair-confusion networks from one coherent common motif. Preserve independent pair rejection when redesigning family evidence.
5. Establish a defensible whole-set policy. The old load cap is still redundant under its pair cap; `phase104/policy_guard.py` documents that mathematical defect. Do not lower a threshold solely to pass a fixture.
6. Then validate unrestricted topology/geometry growth and filled regions. Production generation must begin with 36 empty unfinished identities under coupled constraints from the first construction step. Fixed five-node fixtures do not satisfy that requirement.

Keep fully learned English reading speed, accuracy, comprehension and comfort primary. Density remains secondary without loss. No reward for familiarity, ease of learning, handwriting or decorative aesthetics. Independent contextual/optical and final export checks remain required.

## Runtime and reproduction

Use the verified dependency versions in `phase104/environment.json` and `phase104/requirements.txt`. No new packages were added. Exact font-family controls require DejaVu Sans Mono, Liberation Mono and Noto Sans Mono; no font binaries are bundled. Prefer a suitable Nix environment; otherwise use an isolated environment. Source/runtime fingerprints protect native replay.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py sampling_guard.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py test_path_evidence.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/run.py test_sampling_guard.py
```

The earlier academic comparison remains in `phase96/REPORT.md`. No Bayesian common-cause model, production generator, human reading finding or qualified alphabet is claimed by Phase105.
