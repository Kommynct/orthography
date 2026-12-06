# Phase 94 reproduction

Run from extracted archive root. Dependencies unchanged from environment.json and Phase93; CPU only. Each seed initializes 36 new geometric programs, never reads an earlier alphabet as a synthesis seed. `synth94.py` is the common solver; subsequent modules layer changes on it. `programs.json` is the checkpoint, authoritative for geometric reconstruction; exported `alphabet94.json`/`alphabet92.json` contain the same normalized cubic outlines (second filename for unchanged Phase92 audits). Layout 15 x 29. Case, punctuation and font binary deferred. No qualifying human reading trial.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase94/synth94h.py --seed 94008 --rounds 35
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase94/synth94h.py --export phase94/94008
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase92/audit.py phase94/94008 --full
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase92/regress.py phase94/94008/alphabet92.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase92/components.py phase94/94008/alphabet92.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase94/test94.py phase94/94008/alphabet94.json
```

For other variants: `synth94.py --seed 94001 --rounds 60`, `synth94b.py --seed 94002 --rounds 85` (original terminated by GEOS exception; checkpoint round 11), `synth94c.py --seed 94003 --rounds 55`, `synth94d.py --seed 94004 --rounds 55`, `synth94e.py --seed 94005 --rounds 42`, `synth94f.py --seed 94006 --rounds 38`, `synth94g.py --seed 94007 --rounds 36`. The source was improved incrementally, including undirected-edge deduplication, geometry-error rejection, counter-comparison speedup and export simplification, so replaying earlier synthesis commands with the final source is not promised to reproduce their exact original trajectories. Export from retained checkpoints preserves the programs. Phase 94001 diagnostic export has two raster topology mismatches and is rejected. Other checkpoints and logs record their actual round counts. For native chart only: `python phase94/program_chart.py phase94/94008/programs.json`. Use only final source with fresh seeds for further work. No fixed candidate bank, no population/genome, no handpicked glyphs. Tests read the Phase93 negative fixture only in `fixture94.py` / `test94.py`, after search.

Final status: 94008 completed 35 rounds, passed native active constraints, failed exported structural and position/crowding regressions. 94006 completed but its original strict export failed on r; 94007 intentionally stopped at round 31/36 with checkpoint retained. Use 94008 as a negative regression fixture, not a seed for a fresh generation.
