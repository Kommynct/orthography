# Why holding the winning transform fixed fails

[Protocol](../../../WITNESS_ATTRIBUTION.md) · [Source](https://github.com/Kommynct/orthography/commit/7745b05067ed852da79eebd716f79d2c6dc087b1) · [Request](https://github.com/Kommynct/orthography/commit/117716cad644122b667510a8c5fe500eba884c03) · [Run](https://github.com/Kommynct/orthography/actions/runs/50061398033) · [Archive](https://github.com/Kommynct/orthography/commit/0c9ff2acd1c21c44155d99cbe17db1bcbb72fe51) · [Summary](summary.json) · [9 tests](tests.log) · [Provenance](provenance.txt). [Attempt 1](../response-audit-20261217-02/RECOVERY.md) failed during report assembly. One diagnostic, two attempts.

**Decision.** Reject transform switching as a necessary explanation for the joint regression. Also reject using frozen winners to authorize a move. Retain full maximization. No solver, acceptance or geometry change.

Hold each of the 900 visible comparisons at its own baseline direction and transform. Recompute its score on actual changed masks, then take the maximum including all six recorded axis maxima. Compare to the same baseline .995189309. Counts show visible rows exceeding that baseline by more than 1e−6, distinct from the .74 ceiling.

| Trial | Axis max | Fixed max | Full max | Rows exceeding baseline, fixed → full |
|---|---:|---:|---:|---:|
| Joint | .902131 | .996729 | .996983 | 4 → 8 |
| Pair | .896556 | .993753 | .995232 | 0 → 1 |
| Independent | .903301 | .995957 | .999040 | 2 → 7 |

At the joint trial’s actual worst row, blocks 1 and 3 at 14 px minimized, offsets 2 and 1, holding the transform lowers .983728 to .977033. Switching raises it by .019950. Yet blocks 1 and 2 at 18 px minimized, offsets 0 and 2, already reach .996729 with their baseline transform. Their forecast was .985849. The row that explains the observed maximum and the row sufficient to reject the proposal are different. Only the pair arm changes group verdict. Its one new maximum exceeds baseline by .000043.

![Measured comparison fields at each trial’s actual worst offset](witnesses.png)

Blue and orange represent distinct normalized fields. The dark overlap in the right column shows how closely the extracted strokes coincide. [Filled controls, generating axes, raw and minimized views at 14/18/24](../joint-response-20261215-01/GALLERY.md) · [Nine offsets](../joint-response-20261215-02/GALLERY.md).

On the [6,561 assignments](../response-audit-20261217-01/REPORT.md), frozen winners suggest 3,411 gains. Fully maximizing retains 74 and reverses 3,337 into losses. Even the best frozen maximum is .986403. Frozen-score central prediction RMS error is .044229 on singles, .069702 on corners and .085194 on the joint trial. The corresponding full-score errors are .014062, .020586 and .024265. The displacement, quadratic and remaximization terms can cancel. These are signed components, not independent causal fractions. The masks already include discretization, extraction and minimization. Their individual contributions remain unidentified.

**Verification.** Independent float64 scoring reproduced all 75,600 recorded visible winner values within 4.33e−7 and the .74 decisions. Dense remaximization of blocks 1 and 3 at 14 minimized across 84 cases, 25 offsets and 2,400 directions/transforms per case and offset agreed within 3.50e−7. Other channels had winner verification only. No new renderings or extractions. 283,243 cache hits in 302,400 vector requests. Reconstruction 1.64 s, dense verification 2.67 s, total diagnostic 4.55 s, peak 289,056 KiB. [Arrays](attribution.npz).

**Next.** The negative control cannot test protecting any passing row. Reconstruct the exposed mixed Phase233 table to determine whether protected single-block moves can reach known feasible comparisons, where simultaneous changes are necessary, and which archived options supply that possibility. Keep these results out of autonomous initialization and independent qualification.
