# C2. Extending the H preserves both junctions and exposes the T

[Run 50253191930](https://github.com/Kommynct/orthography/actions/runs/50253191930) · [Protocol](../../../RIVAL_SUPPORT.md) · [All 14 controls and views](GALLERY.md) · [Worst matches](witnesses.png) · [Summary](summary.json) · [Row changes](contrasts.json) · [Manifest](SHA256SUMS)

**Reject the joint repair at both placements.** The bend plus four equal extensions clears every original failure. Both H junctions and all four terminal branches survive. The new failures all involve the sideways T and the H. Some are already present before skeleton minimization. Preserving the connection and lowering the worst score both miss this transfer of conflict to another pair.

## Prespecified comparison

Each group has 2,922 obligations. Six are generating axes. Each of six pairs also has 486 visible rows covering raw and minimized masks at 14, 18 and 24 px with independent placement on each side. Suffix 1 moves only the H by (+.10, −.10). The grids overlap. Counts below are paired challenges on the same geometry. The strict H test checks the actual five chains and their endpoints. All 14 guard sets and all probes for slots 0, 1 and 2 pass.

| Group | H connections after minimization, of 27, 0 / 1 | Failed rows, 0 / 1 | Highest similarity, 0 / 1 |
|---|---:|---:|---:|
| Segment, original H | 23 / 24 | 437 / 500 | .817974 / .817974 |
| Bend, original H | 23 / 24 | 36 / 27 | .962282 / .962282 |
| Segment, four extensions | 27 / 27 | 462 / 458 | .817974 / .817974 |
| Bend, four extensions | 27 / 27 | 25 / 21 | .779372 / .771169 |
| Bend, two diagonal extensions | 27 / 27 | 98 / 114 | .765935 / .770775 |
| Bend, four side tabs | 25 / 24 | 30 / 55 | .803613 / .863142 |
| Bend, extensions plus tabs | 27 / 27 | 11 / 10 | .763315 / .764469 |

Raw masks and the fitting-only intervention preserve the linkage in every case. Pruning alone reproduces every loss in the full observer. Extending all four runs changes the smallest measured margin over the pruning cutoff from −0.586 / −0.841 to +4.957 / +5.128 analysis pixels. See [original](line0-relation.json), [extended](both0-relation.json), [shifted original](line1-relation.json) and [shifted extended](both1-relation.json).

Equal extensions, two longer diagonal extensions and four tabs each add 10.0352 units of ideal area. Their exported area is 63.922874. Diagonal allocation matches total length and preserves the relation, yet fails many more comparisons. Tabs alone leave 18 / 43 failures against the bend and add 12 / 12 against the T. Area alone does not predict survival. Adding tabs after the extensions clears 17 / 12 rows and breaks 3 / 1. Choosing by the smallest count would reward fragile boundary changes.

## Which obligations move?

From the original segment and H to the bend with the extended H, 437 / 500 original failures clear. All 25 / 21 new failures are between slots 1 and 3. The first five offsets already expose 8 / 10, the additional placements 17 / 11. The same new rows block the direct repair of the bend with original H. From the already extended H, bending the segment clears 437 rows at each placement without losing any passes. Reaching that starting state from the original would itself break 25 / 21 passes. There is no protected first step from the original among the two single edits or their combination.

| Group | 14 px either | 18 raw | 18 minimized | 24 raw | 24 minimized | Worst source → target, source and target offsets | Transform |
|---|---:|---:|---:|---:|---:|---|---|
| both0 | 0 | 7 | 0 | 3 | 15 | H → T, 1 and 2, 24 minimized | 204, scales .67 and 1.50, 180°, no reflection |
| both1 | 0 | 2 | 0 | 10 | 9 | H → T, 4 and 2, 24 raw | 192, scales .67 and 1.50, 0°, no reflection |

Both winners compress width relative to height by a factor of .447 before rotation. A winner cannot tell us whether another allowed transformation would still exceed .74. The nominal axes also omit the positive bridge. Separate the two questions by recomputing restricted maxima for attribution and retaining the full comparison for decisions.

## Architectural consequence

The [rejected alphabet](../response-audit-20261218-02/REPORT.md) collapsed at projection. C1 exposed deletion during pruning. C2 repairs that deletion and demonstrates a separate problem with joint feasibility. A change to one glyph can remove the reason for a repair while making a previously safe neighbor fail against it. The constructor needs the complete set of affected comparisons during a proposal and an atomic decision after export. Testing only the repaired relation, or testing the worst score alone, would accept both primary C2 endpoints incorrectly.

[C3](../../../JUNCTION_RESPONSE.md) asks whether changing the third participant's angular relationships opens a protected route. Test every combination of the three edits and all orders, rigid and translation controls, and actual exported comparisons. A clean endpoint and a route to it by single protected edits are different claims. All shapes here are exposed controls. No discovery, human reading or scaling claim.

## Verification

[159 tests](tests.log) passed in 28.502 s. [First attempt](provenance.txt), GitHub-hosted Ubuntu 24 x64, Python 3.13.5. Request 07d098d2, source 2cfba500, archive e1299760. 784 renders, 2,352 extractions per kind and 180 additional observer calls on saved ink. 1,176 blocks, 177,576 initial scores and 572,712 full scores, zero overlap discrepancy. Initial and full directed transform evaluations were 34,568,400 and 99,553,200 with 1,311 / 1,736 and 2,365 / 3,080 point cache hits. Independent dense maxima and recorded winners agree on all flags with maximum absolute error below 9.19e−7. Through summary 231.05 s, including 22.49 s for independent verification. Peak RSS 585,464 KiB.
