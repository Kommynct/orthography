# Phase95 reproduction

Run from archive root, same environment as environment.json. CPU, set OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1. Independent regressions remain unmodified. Fresh generation, not a previous alphabet seed.

```
python phase95/synth95.py --seed 95001 --rounds 24
python phase95/synth95b.py --seed 95002 --rounds 26
python phase95/synth95c.py --seed 95003 --rounds 20
python phase95/synth95d.py --seed 95004 --rounds 22
python phase95/synth95e.py --seed 95005 --rounds 16
```

95001 and 95002 were manually stopped at saved rounds 9 and 13; checkpoints retained. 95003–5 completed and exported. Use corresponding module with `--export phase95/95005` (substitute appropriate variant and path) to reconstruct a checkpoint. Modules layer changes over the Phase94 source and reuse its block solver. Output filenames alphabet94 and alphabet92 are retained for compatible render/audit scripts; they contain Phase95 data. Reproduce audits for a completed run:

```
python phase92/audit.py phase95/95005 --full
python phase92/regress.py phase95/95005/alphabet92.json
python phase92/components.py phase95/95005/alphabet92.json
python phase95/test95.py phase95/95005/alphabet94.json
python phase95/export_observer.py phase95/95005/alphabet94.json
python phase94/test94.py phase95/95005/alphabet94.json
python phase95/proposal_audit.py
```

test95.py uses the direct fixed-template experimental observer and checks the known Phase94 ring fixture. export_observer.py evaluates the position-tolerant hard channels and separately records fixed-template stress. No passing alphabet. Read phase95/REPORT.md before any further work.
