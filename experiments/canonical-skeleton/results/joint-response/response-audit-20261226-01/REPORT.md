# D6. Unequal scaling exposes a conflict that survives projection onto a straight line

[Protocol](../../../COLLISION_ATTRIBUTION.md) · [Source](https://github.com/Kommynct/orthography/commit/5e6b601116ae15eb573b8db0aba89d35acff83fe) · [Request](https://github.com/Kommynct/orthography/commit/9d3f32cd93aa79432301889f13d8021803e8e8ac) · [Run 52031685169](https://github.com/Kommynct/orthography/actions/runs/52031685169) · [Archive](https://github.com/Kommynct/orthography/commit/42581487b9c3093fdec410b9d91592198802d401) · [Manifest](SHA256SUMS) · [Gallery](GALLERY.md)

**Close the D5 diagnosis.** All four [original groups](../response-audit-20261220-06/REPORT.md) remain rejected. Even removing the two most extreme scale ratios in a diagnostic comparison leaves 2,997 failures. Keep all 1,200 transforms, .74 and every guard. No new geometry, proposal or admission.

![D5 actual filled controls. Rows 00, 10, 01 and 11 show the start, branch, bend and both edits.](../response-audit-20261220-06/controls.png)

[Axes](../response-audit-20261220-06/generated-axes.png) · [Raw](../response-audit-20261220-06/raw-controls.png) · [Minimized](../response-audit-20261220-06/minimized-controls.png) · [All 14, 18 and 24 px views, offsets and rejected groups](../response-audit-20261220-06/GALLERY.md)

## Where group 11 crosses .74

Each pair has 6,534 visible rows plus one passing axis row. Columns partition failures by the first nested grid to cross the ceiling after maximizing again in both directions. The last column counts original failed rows with both views supported.

| Pair | Uniform | Other unequal scales suffice | Extreme ratio required | Total | Supported |
|---|---:|---:|---:|---:|---:|
| Junction and bend | 0 | 0 | 0 | 0 | 0 |
| Junction and segment | 0 | 0 | 33 | 33 | 33 |
| Bend and segment | 0 | 2,997 | 3,430 | 6,427 | 6,361 |

Every crossing maps the left member onto the segment. All pairs with the oval still pass. [Counts and histograms](diagnosis.json) · [Row and grid definitions](index.json) · [Selected witnesses](matches.json).

- [Bend](pair-1-2.png). At the 14 px raw peak, offsets 24 and 31, both axes score .725518. Observing the bend alone gives .815885, observing the segment alone .772283, and observing both .870913. Among 6,427 actual failures, only the bend substitution suffices in 4,980, either substitution alone suffices in 1,354, only the segment suffices in 89 and both are needed in four. The counts describe matched substitutions on this grid.
- [Junction](pair-0-2.png). All 33 failures are 18 px minimized. Observing just the junction suffices for all 33. At the peak, offsets 3 and 31, the score goes from .634286 on axes to .755064 on observations.
- Holding horizontal samples and multiplicities fixed while flattening the segment clears only 16 raw bend rows at 18 px and 77 at 24 px, with zero new failures. It leaves 6,334 bend and all 33 junction failures. Thus vertical variation in the observed segment explains little of the obstruction. Axis substitution changes sampling too.
- The bend has 3,162 raw failures and 3,265 minimized failures. Compared with raw against raw, minimized against minimized adds 50 failures and clears two at 18 px. It adds 55 and clears none at 24 px. No correction confined to minimization can resolve the raw conflicts.

## Support and decision

[All five losses](support.png) have simple continuous fitted paths certified by a strictly monotone projection, unchanged by disabling pruning. Four acquire junction pixels in the minimized graph. The remaining 14 px corner loses vertex proximity. [Primitive traces](support.json) locate the extra junctions downstream of fitting, without distinguishing redraw, union and pixel adjacency. This limitation does not change the rejection. Retain the observer and retire the exposed fixtures. Next test [one fresh endpoint and a reversible edit](../../../ARCHITECTURE_REVIEW.md#smallest-positive-test). Avoid relying on curvature alone to separate two observations that unequal scaling can bring into alignment.

## Verification and cost

[214 tests](tests.log) passed in 40.472 s. [Provenance](provenance.txt) records attempt 1 on GitHub-hosted Ubuntu 24.04 x64 image 20261129.29.1, CPython 3.13.5 and the locked CPU runtime. [Wall time](elapsed-seconds.txt) was 61 s excluding tests. Review covered 156,840 existing comparisons and five rollback files. Of 46,533 scored keys, 19,605 reproduced the binding table exactly. Each scorer reused 41,730 of 93,066 directed requests, with 580 distinct inputs from 795 and 61,603,200 actual transform evaluations per scorer.

Primary processing used 18.952 s and 465,032 KiB peak RSS, including 18.139 s scoring. [Independent verification](summary.json) used 37.809 s and 487,068 KiB, including 13.796 s to render and extract, 7.875 s for guards and inputs, and 15.888 s scoring. Restart rebuilt 132 placements and 396 raw/minimized mask pairs. Additional tracing used 10 pairs on the first pass and 35 on restart. All 279,198 directional maxima and selected witnesses agreed within 1.89e−15, identical flags. Rendering and extraction code remain shared. These results establish no physical solution, blind recovery or human reading benefit.
