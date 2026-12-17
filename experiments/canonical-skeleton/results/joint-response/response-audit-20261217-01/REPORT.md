# Phase246 closed. Descent exists, every measured constraint still fails

[Original protocol](../../../JOINT_RESPONSE_PROTOCOL.md) · [Failure and recovery](../joint-response-20261215-01/RECOVERY.md) · [Recovered result](../joint-response-20261215-02/summary.json) · [Analysis plan](../../../RESPONSE_AUDIT.md) · [Results](summary.json) · [Run](https://github.com/Kommynct/orthography/actions/runs/49991030218)

**HOLD.** The joint proposal reduced the old worst row, yet another offset of the same pair became worse. All proposals rolled back. The measured neighborhood admits useful changes on the score scale, but no individual row can pass even in isolation. These are two independent failures. No evidence for exchange, seed reuse, scaling or a change to .74.

## Scope and reproducibility

Original source c3709b8, request 9e9c5c0 (84 tests, tuple/list restart failure). Recovery 8e2d850, request c0ca212 (85 tests, identical saved proposals, exact JSON wire check). One experiment through ba64f38. Analysis [source](https://github.com/Kommynct/orthography/commit/9767b290a9bcc037c378dbcbf79460d3e931e213), [request](https://github.com/Kommynct/orthography/commit/62c36d64a812482ef869003556bfdca69d624f16), [4 tests](tests.log), [runtime](provenance.txt). Both manifests verified. 0.141 s input and model checks, 0.162 s enumeration including independent verification, process peak 74,208 KiB. No new rendering, extraction, search or cache. Timing excludes runner setup and tests.

[Stencil](../joint-response-20261215-01/stencil.npz) verified as six lexicographic unordered pairs × 9 × 9 × 151, all 73,386 values. Option 0 unchanged, then ±.12 radians for three tangent coefficients and ±.08 physical radius. [Index](../joint-response-20261215-01/index.json) holds axis once, then 14, 18, 24, raw before minimized, first phase outermost. Stored reverse means target j. [Scoring](../../../visible_skeleton.py) centers point samples, applies the transform, rescales maximum radius to 11.75, splats around 15.75, blurs at 1.15, normalizes and maximizes cosine over both directions and 1,200 grid settings. The 112² optical pipeline produces 64² masks. Generated axes use approximate per-edge arclength samples. Nominal optical rows are already included.

Each assignment shares one option across all incident pairs. Factor reduction and flat gather agreed on every max, flag count and sum. Row values are exactly representable at 2⁻³⁶. Compare the positive excess above 37/50 in integer units of 1/3,435,973,836,800. [Population](population.npz) · [906 row ranges](ranges.json) · [Pair matrices](compatibility.json) · [Motion](motion.json). The table baseline .9951893091201782 differs from separate five-offset replay .995189368724823 by one float32 step. Use the table baseline for table gains. Strict and >1e−6 counts coincide for both objectives.

| Blocks changed | Assignments | Min worst | Min sum | Improve worst | Improve sum | Improve both |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 1 | .995189 | 184.015678 | 0 | 0 | 0 |
| 1 | 32 | .994276 | 179.213959 | 1 | 20 | 1 |
| 2 | 384 | .994276 | 177.323431 | 7 | 219 | 7 |
| 3 | 2,048 | .993954 | 175.310763 | 12 | 1,160 | 8 |
| 4 | 4,096 | .992878 | 173.604581 | 54 | 2,319 | 38 |
| All | 6,561 | .992878 | 173.604581 | 74 | 3,718 | 54 |

Exact minimum worst **.9928780794143677**, two ties. Minimum sum **596500799889408 / 3435973836800** (173.6045814728737), one optimum. No shared optimum. Worst-score quartiles .996540 / .997246 / .998089, maximum .999921. Sum quartiles 181.605 / 183.525 / 185.449, maximum 194.455. Best worst closes only about 0.91% of the initial gap. Every assignment fails 906/906. Lowest individual score .766734. All rows vary, 904 can improve alone. Even an impossible independent choice per row leaves a worst score ≥.970268.

| Pair | Baseline worst | Local minimum | Better options / 81 | Options at global optimum or below |
|---|---:|---:|---:|---:|
| 01 | .992995 | .959299 | 63 | 62 |
| 02 | .993753 | .985988 | 39 | 27 |
| 03 | .949683 | .925982 | 24 | 81 |
| 12 | .993786 | .991439 | 10 | 5 |
| 13 | .995189 | .992846 | 8 | 1 |
| 23 | .987781 | .982290 | 27 | 72 |

No compatible edge at .74. All six pair maxima can improve individually, at most five together. Independent pair minima imply .992845893 and 167.796428 before shared-block consistency. Neither bound is attained. Joint motion buys a lower worst score than any one or two blocks. Conditional on this table, angle-only moves improve worst 12/2,400 times, radius-only 0/80, mixed 62/4,080. Angle-only achieves the lowest sum. Among single-coordinate families only the third angular mode improves worst. These counts depend on domain size and discretization.

| Constraints considered alone | Axis | 14 raw | 14 min | 18 raw | 18 min | 24 raw | 24 min |
|---|---:|---:|---:|---:|---:|---:|---:|
| Best group worst | .867604 | .962506 | .992256 | .940222 | .992537 | .926933 | .975855 |

All raw together bottom out at .962506, all minimized at .992878. Pair-by-channel minima and sums in [finite.representations](summary.json). The restriction already bites upstream of optical extraction. All 36 block options have clean recorded local, legacy and five-phase topology flags. Combinations have no new independent local audit, all-pair PL or continuous audit, restart or additional offsets. These discrete moves never vary two coordinates in one block. Each original trial does so on every moved block. No bound on the continuous box or unrestricted capacity follows.

## Prediction failure

Exact recovery of the 906 × 16 matrix and frozen predictions. Singular values .127415 to .424771, condition 3.334 in normalized units. Full rank coexists with **zero predicted worst improvements** on the measured domain. Peak MAE .019933. For sum, 3,082 true gains among 3,280 predictions, 636 missed. Aggregate improvement cannot protect the maximum.

| Row population | Rows | Linear RMS | Max error | Direction or ratio/angle/reflection switch | RMS without switch |
|---|---:|---:|---:|---:|---:|
| Single endpoint | 14,496 | .014023 | .082635 | 8,983 | .012284 |
| Both endpoints | 57,984 | .020531 | .103891 | 43,464 | .019090 |

Single-end errors measure the even remainder of central differencing. Two-end mixed differences alone have RMS .012779, maximum .100199. These are reused dependent observations. Counting equal axis ratios together yields 912 settings per direction (12-decimal ratio convention). Winner changes also occur on 14–23 unchanged overlap rows per group with drift ≤3.58e−7 and identical flags. An index change alone cannot identify the mechanism.

| Actual group | Worst five | Worst additional | Old worst row after move | New worst phases |
|---|---:|---:|---:|---|
| Baseline | .995189 | .997743 | .995189 | 0,0 |
| Joint | .996983 | .998512 | .994489 | 2,1 |
| Pair | .995232 | .997096 | .978521 | 2,4 |
| Independent | .999040 | .997832 | .991031 | 3,3 |

All winners are pair 1,3 at 14 minimized. Joint predicted gain .003662, actual −.001794. The decisive row (−.05,0) against (+.05,0) started .983728, predicted .982800, reached .996983. Its winner changed from target 3, transform 217 to target 1, transform 346. Largest error .095611 was a different row, pair 0,3 at 24 minimized. All 906 + 2,016 rows already failed, so protection had no positive test. Pixel overlap exact. Four recorded restart and physical/legacy checks passed, all six two-way region checks per group completed, no detected PL copies. General curved equivalence unresolved.

[Original views](../joint-response-20261215-01/GALLERY.md) · [Nine offsets](../joint-response-20261215-02/GALLERY.md). The second and fourth curved paths often reduce to short near-straight strokes. Joint maximum node shifts by block were .060, .070, .110, .309 cell units. At 14 px, mean changed raw/minimized mask pixels were 28.5/33.15 compared with 20.81/28.94 from baseline offset changes alone (different comparison sets). These counts show variation, not perceptual distance or causal attribution.

## Diagnosis and smallest discriminators

| Explanation | Support, counterevidence and remaining test |
|---|---|
| Implementation | Serialization defect real and isolated. Exact matrix, overlap and guard records survive. Shared extraction could still be wrong. Independently reconstruct critical rows from retained masks. |
| Chart | Four open chains already collide on generating axes. All columns respond. Compare fixed versus genuinely different broad structures under identical checks. |
| Range | Only one nonzero magnitude per coordinate. No extrapolation. Compare smaller and larger displacements on a known opportunity if needed. |
| Capacity | This domain has no passing edge. [Phase233](../../measured-joint-feedback/measured-joint-feedback-20261215-01/REPORT.md) supplies counterevidence to universal impossibility. Separate target access, finite existence and discovery. |
| Incompatibility | Shared choices prevent simultaneous improvements, but single-row failures alone suffice here. Use an independently feasible mixed case to test protection. |
| Model | Earliest demonstrated proposal error is the single-end approximation, before cross-block interaction. Determine how much remaximization contributes with the original witness fixed. Within-block interactions remain unisolated. |
| Optimization | The model misses all 74 finite gains yet forecasts an off-table gain. No evidence the LP failed to solve its model. Compare matched proposal mechanisms only after known opportunities and measurement controls. |
| Transfer | Pair improves extra offsets only. Joint fails already on construction. Compare disjoint perturbations prospectively, never adapt to this audit. |

No production solver selected. No threshold, formal gate, candidate or geometry change.
