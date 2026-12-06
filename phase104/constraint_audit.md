# Native constraint audit

## Findings supported by replay

Phase103 was an infeasible working state. Replaying the seed-102 initial state and saved round-2 parameters reproduced all 115 legacy residuals exactly. There is no demonstrated contradiction in the constraint system and no proof that this native fixture is infeasible.

1. **Most finite-difference variables could not affect the native shapes.** Each initial identity contributed 45 continuous scalars to normalized directions, but only 18 could affect its active geometry. The other 27 were unused-node coordinates/widths, inactive-edge bends, angles at nonsmooth nodes, and smooth logits whose sign did not change. Perturbing all 108 such scalars across four identities by +0.25 changed none of the 230 legacy/anchored residuals. Thus 60% of the initial direction components consumed trust-region norm without changing geometry. At the saved state all smooth logits remain negative, so all tangent-angle changes remain native no-ops. Use active geometry support for local derivatives, and treat hard relation activation as a separate discrete operation.

2. **The minimax LP has no progress objective once its worst constraint cannot move.** A two-residual regression, `(0.1, 0.09-x)`, gives the historical LP an optimum of 0.1 at every feasible positive step. HiGHS returns zero step. A second LP that retains the optimum maximum while minimizing positive residual slacks reduces positive sum from 0.19 to 0.10 without worsening the maximum. This reproduces an algorithmic tie defect; it does not establish that this particular plateau occurred in the two saved native rounds. Use a lexicographic second stage and test exact native residuals afterward.

3. **Joint evaluation did not imply joint continuous movement.** Only identity 0 changed coordinates, widths, bends, angles, or smooth logits in Phase103. All four changed edge gates. The single L1-bounded LP can select one identity's directions because its objective is sparse and indifferent to which blocks move. This is compatible with a joint constraint solve, but claims that all four coordinates moved are incorrect. Do not force gratuitous motion merely to claim simultaneous generation; distinguish block measurements, coupled constraints, and accepted parameter support.

4. **The saved state cannot resume the exact stochastic trajectory by itself.** It contains parameters, residuals, keys, round, and seed, but no generator state, next trust radius, evaluation count, original parameter vector, history, policy fingerprint, or source fingerprint. Restarting the function overwrites its output and reconstructs the initial state. Save complete continuation state atomically and verify interrupted/uninterrupted parity.

## Why the strict commit was correctly rejected

Worst residual improved from 0.25 to 0.17432360751445142, but seven constraints remained violated. Two crossed their allowed commit limits:

| Constraint | Initial | Phase103 |
| --- | ---: | ---: |
| `cluster/whole_ink/3` | 0.06825336056497622 | 0.07098604660779184 |
| `optical/2.5/center/0/1` | -0.5335920428289462 | 0.09652444298799878 |

The optical pair was initially feasible and became infeasible. The commit gate prevented that regression; weakening it would hide the failure. Internal restoration can trade violations, but a completed state still needs the full unchanged gate.

## Remaining limitations

- `Native.eval` catches `ValueError` from the complete `assess_model` call, conflating invalid geometry with observer/programming failures. Restrict expected invalid-geometry handling to native construction/raster validation; let unexpected observer failures surface.
- Discrete trials flip gates at fixed coordinates. Inactive geometry receives no native derivative and may be rejected before geometry restoration can repair the newly activated primitive. This limits topology/geometry co-design; it is not evidence that current failure necessarily requires such a move.
- The fixture has five vertices per identity, does not invoke graph growth or cycle discovery, and does not optimize fill variables. It cannot qualify the complete graph-construction search space.
- The fixture load inequalities are redundant for **every alphabet size whenever the pair caps pass**. Each feasible pair score is at most 0.9, so `sum_j(score_ij**4) <= (n-1)*0.9**4 < n*0.9`, the configured load cap. At 36 identities the bound is 22.9635, while the cap is 32.4. With four identities the load is at most 3 even when pair caps fail, below its cap of 3.6. Thus this policy cannot detect extra crowding among individually pair-feasible rivals through the load channel. Existing thresholds stay unchanged for the controlled native experiment; neither four- nor 36-identity success would validate that load constraint. Cluster inequalities are separate and this proof does not invalidate them.
- A small fixture and experimental optical/structural thresholds cannot establish human reading performance or qualify another alphabet.

## Reproduction

Use existing project dependencies, with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1`, then run `python phase104/constraint_audit.py` from archive root. The JSON includes source hashes, exact checkpoint parity, no-op regression, LP tie regression, and every remaining positive constraint. No policy, historical source, glyph seed, or production alphabet changed by this audit.
