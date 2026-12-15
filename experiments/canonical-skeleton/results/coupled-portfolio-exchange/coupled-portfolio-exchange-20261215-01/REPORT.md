# Phase232 — successful coupled exchange, incomplete optical distinction

[Run 49536367988](https://github.com/Kommynct/orthography/actions/runs/49536367988), request 60f8ef39dafedf9ec872762816e4b7f9a43f5203. 102/102 tests. [Summary](summary.json). Fresh four empty states, final retained IDs 17,18,20,13; balanced selection ID17.

| Metric | Phase231 | Phase232 selected |
| --- | ---: | ---: |
| Generating-axis violations | 0/6 | 0/6 |
| Legacy physical flags | 0 | 0 |
| Nominal visible flags | 12/36 | 3/36 |
| Five-phase flags | 249/900 | 82/900 |
| Worst five-phase similarity | .809001 | .788221 |
| Nine-phase flags | 820/2916 | 272/2916 |
| Worst nine-phase similarity | .821111 | .788274 |
| Worst sweep discrepancy | 2.65e-13 | .031404 |

Zero exploratory physical, topology, unsupported axis and exact affine flags; four cohesive bodies, one counter, worst generating-axis similarity .712733, min affine residual .251489. Nominal/phase parity 0. 222 of 272 audit flags involve pair 0/3; 11 on 0/2 and 39 on 2/3. Actual [filled](final-group/controls.png), [axes](final-group/generated-axes.png), [raw](final-group/raw-controls.png), [minimized](final-group/minimized-controls.png), [all nine minimized phases](final-phases-minimized.png) and [trial gallery](controls.png) reviewed. First identity loses a branch in 14px minimized phases, becomes a bend resembling fourth identity. Counter stable. Selected sweep discrepancy limited to third body. No formal qualification.

Same-run exchanges actually selected: ID11 in round2 (one replacement), IDs17,18,20 in round4 (two, three and two replacements). In round4 1343 of 2397 eligible choices include an exchange. No simultaneously feasible measured choice in any round. Alternate ID18 passes all axis/legacy/physical and nominal rows, 53/900 independent-phase flags (.791921 worst), zero sweep discrepancy. Its nine-phase audit was not performed; do not infer its audit result. Componentwise Pareto retention preserves count/severity trade-offs. Improvements versus Phase231 are descriptive, not isolated causal attribution of exchange alone.

Next [Phase233 measured joint feedback](../../../MEASURED_JOINT_FEEDBACK_PROTOCOL.md): use actual first-stage joint responses to guide reserved second-stage geometric edits against all incident rivals and weakest terminal survival, keep same option/affine trial caps, verify intermediate table parity, audit every retained final group without selection on extra diagonal phases. No old geometry seed, threshold changes or scaling.
