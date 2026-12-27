# D12. The stem survives, a fixed opening disappears

[Protocol](../../../PROJECTING_STEM.md) · [Source](https://github.com/Kommynct/orthography/commit/9d933702e5752f46a0d1570ba507bce88ebf96b0) · [Request](https://github.com/Kommynct/orthography/commit/e05682ea280f0cbdfa5e2adc37b1c063d5b4d331) · [Run 52044829728](https://github.com/Kommynct/orthography/actions/runs/52044829728) · [Archive](https://github.com/Kommynct/orthography/commit/724ac6ba2b63f056e971194c52bf09101906fc52) · [Manifest](SHA256SUMS)

**Reject and restore the start.** The new terminal clears every 0–3 failure. All 198 paired views confirm the intervention. However, a fixed member loses one hole in every 14 px observation. The new stem now resembles that member in 2,178 previously passing comparisons. A further 2,175 failures are beyond the reach of the edit.

![Actual vector groups before and after adding the stem](controls.png)

[Generating axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [All placements and witnesses](GALLERY.md) · [Rows](index.json) · [Transaction](control.json)

## Earliest obstruction

Slot 2, both states. Two holes at export, fine sweep and rendered ink. The [traces](start-guards.json) at all 33 placements go from two to one at **filtering** at 14 px. One persists through normalization, thresholding, raw thinning and minimization. All 66 extractions at this size fail. Both larger sizes retain both holes. The nominal views show the left opening disappears while the other remains. Slot 2 alone violates visible topology. No affine or unresolved pair. The two simple closed axes are provably distinct, yet their 14 px raw comparison reaches .995022.

The left and right loops have the same horizontal clearance. The right is taller. [D9](../response-audit-20261227-05/REPORT.md) and [D10](../response-audit-20261227-06/REPORT.md) show that two openings can survive the pipeline. The comparisons differ in multiple dimensions, so no single radius or area cutoff follows. This loss occurs before D11's redraw calculation.

## All six pairs

| Pair | Start failures | End failures | End axis | End peak |
|---|---:|---:|---:|---:|
| [0–1](pair-0-1.png) | 0 | 0 | .592051 | .674457 |
| [0–2](pair-0-2.png) | 0 | 2,178 | .570451 | .972706 |
| [0–3](pair-0-3.png) | 6,535 | 0 | .472191 | .570418 |
| [1–2](pair-1-2.png) | 2,175 | 2,175 | .659633 | .845840 |
| [1–3](pair-1-3.png) | 0 | 0 | .284480 | .343971 |
| [2–3](pair-2-3.png) | 0 | 0 | .677949 | .727121 |

- All 6,535 repairs have full support. [Row 13269](repaired.png) drops from .995022 to .508460. The four original spans and poles remain, area rises from 46.2982 to 57.4701 and the new site switches as required. [Physical evidence](restart.json).
- Of 13,070 incident passes, all 1,089 raw and all 1,089 minimized 14 px rows on 0–2 break. [Row 7658](lost.png) rises from .412874 to .972706. The fixed 1–2 failures comprise 1,089 raw and 1,086 minimized. Every surviving failure involves an unsupported view. Every one counts.
- Axes go from one failure to zero. Visible failures go from 200 to 100 in the first five, 648 to 324 in the first nine and 8,061 to 4,029 outside the nine. All three family excesses decrease. Overall decrease .022316, fixed error zero. The new failures and fixed conflict independently block repair. [Result](state.json) reproduces the start byte for byte.

## Verification and decision

[240 tests](tests.log) passed in 40.388 s. [Provenance](provenance.txt) records attempt 1, public hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked packages. [129 s](elapsed-seconds.txt) excluding tests. [Primary](primary-cost.json) 60.900 s, 504,096 KiB peak, including 16.957 rendering, 15.868 guards and 27.805 scoring. Restart 60.120 s, 539,452 KiB, including 15.945 rendering, 16.968 guards and integrity and 27.207 scoring. Two passes total 528 placements and 1,584 raw and 1,584 minimized masks. Each scorer reused 624 of 1,592 point requests and evaluated 185,520,000 directed transform scores.

[Independent verification](verification.json) reproduced all 78,420 rows and 156,840 directional maxima and selected scores within 1e−15 with identical flags. [Winners](measurement.json) show 12,230 exact and 28,236 near ties within 1e−12. Separately, 928 direction gaps lie within tolerance across reduced comparisons. 19,595 reduced winners change, 3,429 in direction. Rendering and extraction are shared. Actual galleries confirm the loss.

Retire the group. Test [division of a single opening](../../../DIVIDE_OPENING.md) with both intended cavities in the edited member. This makes the vulnerable relationship an explicit intervention with independently checked survival. No coupling or scale increase.
