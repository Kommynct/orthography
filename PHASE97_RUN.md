# Phase97 reproduction

Read START_HERE.md, RUN.md, phase96/REPORT.md and phase97/REPORT.md. The Phase97 report supersedes any earlier candidate recommendations. Run from archive root with the dependencies of environment.json plus the installed numerical/geometry libraries used by the source. CPU. Set OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1.

```
python phase97/validate.py
python phase97/validate_combined.py
python phase97/validate_junctions.py
python phase97/solver_compact.py
python phase97/generate.py --seed 97001 --rounds 12
python phase97/strict_generate.py --seed 97002 --rounds 12
python phase97/cut_generate.py --seed 97003 --rounds 10 --workers 3
python phase97/refine_joint.py phase97/97002 phase97/97002_refine --steps 35 --project
```

97002 stopped after 7 rounds and 97003 after 6; the saved checkpoints are authoritative. Time-limited MIP solutions need not replay bit-for-bit. Re-export the saved geometry with the relevant generator `--export phase97/97002` or `--export phase97/97003`. Independent audits run as before:

```
python phase92/audit.py phase97/97002 --full
python phase92/regress.py phase97/97002/alphabet92.json
python phase92/components.py phase97/97002/alphabet92.json
```

97003 only exported, not independently fully audited. Filenames alphabet94/alphabet92 retained for backwards compatibility; data are Phase97. No accepted alphabet.
