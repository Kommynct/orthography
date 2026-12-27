# D10. A feasible four-member endpoint, without a qualifying repair

[Protocol](../../../BALANCED_HINGE.md) · [Source](https://github.com/Kommynct/orthography/commit/64f60f25cebb5052e6a685fafb07e0673bde5fea) · [Request](https://github.com/Kommynct/orthography/commit/1022ac02f86d50a75543c20f881bd99c867ff5ce) · [Run 52042257751](https://github.com/Kommynct/orthography/actions/runs/52042257751) · [Archive](https://github.com/Kommynct/orthography/commit/a454739ca7626b0a20ec8232b8044cdbf0b2206f) · [Manifest](SHA256SUMS)

**Accept bounded endpoint existence. Reject the repair and retain the original bytes.** All 39,210 endpoint rows pass with full physical and structural support. The hinge removes all 13,070 initial failures, with zero new failures. But at two starting placements the minimized line has five tips and three junctions. The intervention therefore lacks complete paired support. Do not advance to coupling or treat the supplied endpoint as a construction.

![Both actual groups. The top row has the interval. The bottom row has the three arms.](controls.png)

[Axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Complete gallery](GALLERY.md) · [Index](index.json) · [Decision](control.json)

## The only exclusion

[Starting observations](start-guards.json) identify slot 0, offsets 19 and 31, 14 px minimized. Their x displacements are opposite (±.0803571) with the same y displacement (.0267857). All six stages keep one component, zero holes and the required sites. Both raw paths have two tips, no junction pixels and straddle the center. Both minimized paths have five tips, three junction pixels and fail straddling. This discrepancy is too fine to judge from thumbnails. The counts come from the exact masks. None of the other 790 starting extractions or 792 [endpoint extractions](end-guards.json) loses a required relationship.

[Physical comparison](restart.json) verifies increased area, both lateral relocations and the vertical site across both envelope bounds, fine geometry and exports. The exported symmetric difference is 48.7280 square cell units. Both states pass the physical, legacy, continuous and supported exact checks. The full vector, axis and placement panels show a consistent balanced junction, a projecting loop, two loops joined by a bridge and a plain oval at the endpoint. No further visual rejection. This is evidence about one supplied group at one advance and the measured placements only.

## All failures share the edited member

| Pair | Initial failures | Final failures | Final axis | Final peak |
|---|---:|---:|---:|---:|
| [0–1](pair-0-1.png) | 6,535 | 0 | .604329 | .709582 |
| [0–2](pair-0-2.png) | 6,535 | 0 | .634613 | .670535 |
| [0–3](pair-0-3.png) | 0 | 0 | .282710 | .341268 |
| [1–2](pair-1-2.png) | 0 | 0 | .606693 | .659963 |
| [1–3](pair-1-3.png) | 0 | 0 | .449918 | .553969 |
| [2–3](pair-2-3.png) | 0 | 0 | .683769 | .722664 |

Both predicted pairs fail on axes and every visible row initially. Each has 66 visible failures with unsupported starting views. Exclude none. Two initial axis failures, 300 visible failures in the first five-offset subset, 972 in the original nine and 12,096 in the remaining placements. Every incident pass at risk (6,535) survives. Fixed drift zero. All family excesses vanish. Overall excess drops .192701. Neither this coverage nor full endpoint support overrides the paired-view requirement. [Result](state.json) is byte-identical to the starting checkpoint.

- [Row 7498](repaired.png) falls from .932701 to .610450 at 14 px raw, offsets 29 and 5. The opposite direction wins after opening. The final closest pair is fixed, 2–3 at 18 px raw, offsets 2 and 0. The margin is .017336 on this finite grid.
- [Winners](measurement.json). There are 17,833 exact and 24,579 near ties within 1e−12 across 156,840 directional maxima. No direction gaps within tolerance. 19,175 reduced winners change direction or transform, including 7,249 direction changes.

## Verification and next decision

[233 tests](tests.log) passed in 39.734 s. [Provenance](provenance.txt) records attempt 1, public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked CPU runtime. [124 s](elapsed-seconds.txt) excluding tests. Primary 58.249 s, 502,116 KiB peak, including 17.297 rendering, 15.582 guards and 25.058 scoring. Restart 57.360 s, 538,636 KiB, including 16.415 rendering, 16.573 guards and integrity and 24.372 scoring. Two passes total 528 placements and 1,584 masks of each type. Each scorer reused 694 of 1,592 point requests and evaluated 159,595,200 directed transform scores. [Independent verification](verification.json) reproduced all rows, directional maxima and primary chosen scores within 1e−15 with identical flags. Shared rendering and extraction cannot exclude a common defect.

Retire the controls from construction and hidden tests. Unlike [D6](../response-audit-20261226-01/REPORT.md), the minimization discrepancy alone blocks an edge. Reopen [the redraw calculation](../../../EXACT_REDRAW.md) under a prospective matched control. Keep D10 and every original veto binding.
