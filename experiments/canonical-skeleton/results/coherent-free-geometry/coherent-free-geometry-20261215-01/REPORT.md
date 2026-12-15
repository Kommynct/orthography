# Phase227 — improved coherence, not structural qualification

[Run 49496806476](https://github.com/Kommynct/orthography/actions/runs/49496806476), request ff7e7bbe0aae462fdbaa2b48e0c194fecf775ba6. 80/80 tests. [Summary](summary.json). Five accepted joint transactions, fresh empty geometry, identical Phase226 birth selection.

| Metric | Phase226 | Phase227 |
| --- | ---: | ---: |
| Nominal visible violations | 0/36 | 0/36 |
| Worst nominal visible similarity | .724738 | .693471 |
| Worst unsupported axis length fraction | .182251 | 0 |
| Worst sweep discrepancy | .097623 | 0 |
| Worst generated/extracted physical RMS | 1.321854 | .505824 |
| Generating axes present | 3/4 | 3/4 |
| Shifted-phase visible violations | 3/144 | 4/144 |
| Worst shifted-phase visible similarity | .760354 | .797104 |

Both nominal and all applicable generating-axis comparisons pass, exact affine flags 0/6, minimum residual .255534. Pair-table remeasurement parity 0. All three generated-axis bodies are actual sweeps, no unsupported centerline or independent signed modifications. Counter retained. Fourth body has no generating axis, two disconnected pieces, and opening loss .116057; second body is two almost equally sized detached parts (worst minor share .482558). Legacy flags remain 4 across two bodies (connected body, erosion survival, cubic regularity); missing fourth legacy evaluation. No full structural feasibility.

Actual [filled](controls.png), [axes](generated-axes.png), [raw](raw-controls.png) and [minimized](minimized-controls.png) galleries inspected. Selected group has a simple line, two short detached sweeps, closed sweep, irregular detached filled shape. Better coherence can coexist with overly simple or detached shapes; not a clean inventory. No topology quota or old seed. Nominal pass insufficient: four synchronous physical phase shifts expose four additional visible violations, mostly pair 0/1 at 24px; all tested extraction topology stable. [Phase228](../../../PHASE_ROBUST_GEOMETRY_PROTOCOL.md) moves actual phase/scale checks into joint selection with independently perturbed pair operands. Complete generating axes, physical/legacy and robust optical constraints still required before scaling.
