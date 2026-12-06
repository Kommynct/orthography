# Run from extracted archive root

Existing Phase91 source is unchanged. CPU Python dependencies: NumPy, SciPy, PyTorch, scikit-image, Shapely, Pillow, CairoSVG, cairocffi, fontTools; system Cairo, fontconfig and actual DejaVu Sans Mono, Liberation Mono, Noto Sans Mono controls. No fonts bundled. See environment.json for versions observed during handoff check. No new packages installed. Use existing environment or isolated package environment; on NixOS use nixpkgs rather than global pip. Confirm exact font matches, not fallback.

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python phase91/synth.py --seed 91005 --pool 850
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=3 python phase91/refine.py phase91/91005 phase91/91006
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=3 python phase91/audit.py phase91/91006 --full
```

These reproduce the old experiment; for new work use fresh seeds and output directories. 91005/programs.json is kept ONLY to replay the Phase91 refinement without regenerating the bank. 91006 contains the final chart/specimen, authoritative graph programs, editable filled cubic geometry, full audit, export parity and refinement trace. Do not reuse either as seed for new generation. The old generator is not an exact constrained optimizer. Refinement is fixed-topology and uses fixed sampled active contexts. Historical `phase89`/`phase90` Python modules are transitively imported for observer/geometry utilities; their obsolete main entry points may refer to omitted artifacts. Do not execute those old generators. Prior report run commands are historical; only the three above constitute current workflow. Negative fixtures from 83, 88, 90 are for independent regression tests only.

Phase85 optical audit is exhaustive within its known-slot model; it is not an open recognition or reading benchmark. Corpus tables are full token frequencies with original provenance metadata, not contiguous prose. `orthography_phase69/lexicon69.py` rebuilds word and numeral subsets from them. `SHA256SUMS` authenticates archive contents. `python smoke_check.py` verifies imports, corpus parsing, exact gate, existing graph validity and cubic raster/export consistency; it does not rerun synthesis or full audits.
