# Phase 93: coupled geometric synthesis

Run from archive root with existing dependencies specified in `environment.json`. No new packages, font files or glyph seeds. `phase93/93005_vector` is the final exported experimental candidate. No human fluency claim or release qualification. See `phase93/REPORT.md`.

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python phase93/joint_motif.py --seed 93005 --rounds 95
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python phase93/export_geometry.py phase93/93005 phase93/93005_vector
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python phase92/audit.py phase93/93005_vector --full
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python phase92/regress.py phase93/93005_vector/alphabet92.json
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python phase92/components.py phase93/93005_vector/alphabet92.json
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python phase93/compare_joint.py
```

For other generated sets: `joint.py --seed 93001 --rounds 100`, `joint_regions.py --seed 93002 --rounds 140`, `joint_coherent.py --seed 93003 --rounds 170`, `joint_network.py --seed 93004 --rounds 105` (the supplied checkpoint was intentionally stopped at round 50 and exported, not a completed 105-round run). These use the same joint solver, progressively extended; the one-option solver was generalized to multiple options during experimentation. Exact rerun equality has not been independently checked. The checkpoint and programs are sufficient to reproduce the delivered vector export independently from search. Existing Phase92 audit, regression and component scripts are unchanged. Phase92 92006 and 92009 are retained as negative fixtures, not generation seeds. Earlier baseline files are retained only for required imports, corpus provenance and independent controls. All five runs generated from scratch; no per-glyph manual selection or edits.
