# T007 handoff

Candidate: T007_z_arms.svg. Parent accepted/R550.svg is immutable. Root owns acceptance and integration; no active file or Git branch was changed by this task.

- PROTOCOL.md was written before geometry editing and comparative results.
- REPORT.md records recommendation, measured costs, inspected conditions and uncertainty.
- geometry.json and diagnostic_summary.json contain compact measurements; evaluation/ retains full pair table, conditions, specimen dimensions and sequence coverage.
- complete_T007.png shows all36 labeled bases, case examples, required specimen and strong Latin controls.
- rivals_*.png covers every identity at18/24 and four14px phases in both declared layouts.
- focus_*.png covers primary/base repeats and mixed-case/repeated-capital interactions.
- pairs_*.png and mixed_*.png compare R545, R550 and T007 under balanced identity distributions.
- controls_18.png and controls_24.png compare the three SVG inventories with Nimbus Sans Narrow, Roboto Condensed and Source Serif4 opsz20.
- RENDER_LOG.md records the conservative control-panel width-guard correction; no glyph, condition or image scale changed.

Reproduce from repository root with existing pinned environment and comparator inputs:

```sh
python experiments/manual-r545/trials/T007/build_and_review.py
python experiments/manual-r545/trials/T007/summarize_diagnostics.py
```

Input font binaries remain external pinned comparator inputs. No production candidate font is built.
