# Phase225 — autonomous geometry controls, structural rejection

[Run 49491802969](https://github.com/Kommynct/orthography/actions/runs/49491802969), request cd0202edde17a52a4a0ebfc98ef306de79781698. 70/70 regression tests. [Summary](summary.json). Four genuinely empty states; 2 accepted transactions including birth, no formal admission.

| Metric | Initial | Final |
| --- | ---: | ---: |
| Visible violations | 33/36 | 17/36 |
| Worst visible similarity | .957217 | .879220 |
| Min continuous affine residual | .154427 | .214067 |
| Exact affine flags | 0 | 0 |
| Exploratory physical flags | 0 | 0 |
| Generating axes present | 2/4 | 2/4 |
| Filled-region counters | 0 | 0 |

Independent visible pair-table parity 0. Worst similarity under +/- .05 physical phase shifts .978058; zero extraction errors, topology stable but distinction unstable. No legacy pass for two boundary-only states. Eighteen materialized proposals with counters, none selected; no counter quota. Actual [filled](controls.png), [generated axes](generated-axes.png), [raw](raw-controls.png) and [minimized](minimized-controls.png) galleries inspected: irregular filled lobes, largely simple extracted curves/branches, distinctiveness insufficient.

Rounds 2–4: all 12 evaluated improving combinations rejected by Phase225 affine monotonicity, all had zero detected exact affine flags. Round 2 strongest visible candidate .806664, min affine residual .212177 (incumbent .214067), worst applicable generating-axis similarity .833472. No conclusion about human similarity or absolute affine equivalence. This is a restoration-policy deadlock, not proof that no geometry is feasible. Bounded transform search remains limited. Preserve rejected archive, never seed new synthesis.

Next [Phase226](../../../AFFINE_JOINT_SELECTION_PROTOCOL.md): separate exact transform prohibition from uncalibrated near-affine residual, exchange actual affine maps into signed-area proposals and measured joint candidate selection. Then coherent structural boundary/axis construction, phase-robust distinction, four-state qualification, scaling only after demonstrated competence. No recognition/width/assignment/observer work.
