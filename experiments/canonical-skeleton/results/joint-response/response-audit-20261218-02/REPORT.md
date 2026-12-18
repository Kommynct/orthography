# Three different failure mechanisms at four and 36

[Run 50251792171](https://github.com/Kommynct/orthography/actions/runs/50251792171) · [Protocol](../../../STRUCTURAL_SURVIVAL.md) · [All 12 comparisons](GALLERY.md) · [Scores and incidence](summary.json) · [Transitions](transitions.json) · [Census](census.json) · [Manifest](SHA256SUMS)

**Retire the old full-size projection. Preserve the complete comparison.** The alphabet already has 603 failing pairs on raw views. The exposed squiggle and line fail at every intervention. C1 has a different mechanism. Short terminal pruning removes both junctions from the unchanged rival at four placements. Fitting then increases its similarity to a bend. Use the latter as a controlled test of a physical repair.

## One slot accounts for every passing pair in the 36

[Original geometry, axes, skeletons and native specimens](../response-audit-20261217-12/alphabet/GALLERY.md) · [Projection attribution](../response-audit-20261217-14/REPORT.md)

Each row gives the number of four-slot subsets with the indicated number of failing pairs out of six. Entries count overlapping subsets of the same frozen result. No subsets were selected.

| Evidence | Failed pairs of 630 | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Axes | 572 | 0 | 61 | 424 | 6,368 | 2,691 | 6,051 | 43,310 |
| Raw | 603 | 0 | 0 | 0 | 2,925 | 2,808 | 756 | 52,416 |
| Minimized | 608 | 0 | 0 | 0 | 1,540 | 3,003 | 1,716 | 52,646 |
| Nominal with axes | 601 | 0 | 0 | 0 | 3,654 | 2,436 | 435 | 52,380 |
| Full | 609 | 0 | 0 | 0 | 1,330 | 2,940 | 1,911 | 52,724 |

All 58,905 subsets already fail on axes. On full evidence 52,724 (89.5%) fail every pair. Adding axes to raw changes no pair decision. Minimization adds six failing pairs to that union. Fixing extraction alone cannot repair the full-size output.

**Stronger implication.** Draw an edge for each passing pair. For 21 edges there are 210 pairs of edges. Two edges sharing a vertex occur together in 33 four-slot subsets. Disjoint edges occur together in one. The full histogram gives 3 × 1,330 + 2,940 = 6,930 such co-occurrences, exactly 33 × 210. Every two edges intersect. More than three distinct pairwise intersecting edges in a simple graph must share a single vertex. The nominal histogram gives the same equality for 29 edges (3 × 3,654 + 2,436 = 33 × 406). The eight nominal passes lost under independent offsets [all share P](../response-audit-20261217-13/REPORT.md). Hence P is the common vertex, and every one of the 595 pairs among the other 35 slots fails. Even a mutually passing triple is absent. P is just an index. The 21 partners have no implication of individual adequacy. The same argument gives one common vertex for raw (3 × 2,925 + 2,808 = 33 × 351), necessarily P since its 27 edges include all 21 full passes.

## What the four-glyph comparisons actually separate

[Supplied A2 panel](../response-audit-20261217-09/GALLERY.md) · [Measured terminal repair](../response-audit-20261217-05/GALLERY.md) · [C1](../response-audit-20261217-15/GALLERY.md)

- A2 P and Q. At 14, 18 and 24 px the squiggle and the line fail all 81 independent offset pairs in every one of the 16 crossed raw, prune-only, fit-only and full comparisons. P's 14 px peak rises from .955014 raw to .991482 full. Fitting visibly flattens the bend. That change cannot explain the original failures. P has 647 failed rows overall, Q has 1,444 and fails its guards. The scores do not establish human confusion.
- Phase233's earlier passing context, ID13. On the common nine-offset domain S0 → T0 removes 23 failures and S1 → T1 removes 21, no new losses, peaks .730125 and .736902. The original 13-offset comparison counted 33 and 35. Translation S0 → S1 lowers the peak but introduces 19 failures. T1's focal pair passes the official raw/raw and full/full views. Comparing the raw junction with the fitted rival instead creates three 14 px flags and one 18 px flag. Mixed views are diagnostic interventions only.
- C1. The bend passes all raw rows and all axes in both placements. The 36 new failures at each placement all involve the unchanged bridge at one of four diagonal offsets. In every affected view raw and fit alone have four terminals and two junction pixels. Pruning and full each have two terminals and zero junctions. A pruned H becomes a three-sided path. The fit turns that path into an arch. At all five other offsets the original counts survive every treatment.

![C1, both sides of each intervention](bow.png)

### C1, 14 px failures among 81 offsets

| Bend treatment | Bridge raw | Bridge pruned alone | Bridge fitted alone | Bridge full |
|---|---:|---:|---:|---:|
| Raw | 0 | 28 | 0 | 36 |
| Full | 0 | 7 | 0 | 36 |
| Shifted, raw | 0 | 32 | 0 | 36 |
| Shifted, full | 0 | 13 | 0 | 36 |

With the bend full, pruning the bridge alone suffices for 7 failures and the combination is required for 29. After shifting the bend the split is 13 and 23. With the bridge full, all four bend treatments fail the same 36 rows. A fit-only change on the bridge creates none. The two placements share a rival. These observations identify the loss within the tested operations. They cannot establish whether that loss is perceptually appropriate. Disabling pruning or substituting the most favorable mask would invalidate the comparison.

![A2 bend and line](P-source.png)

## Verification and decision

[155 tests](tests.log) passed including both [corrected controls](../response-audit-20261218-01/REPORT.md). First attempt on public hosted Ubuntu 24 x64 with pinned Python 3.13.5. [Provenance](provenance.txt) records request 3a037445 on source d1937114. Archive 09254355. 432 requests for saved ink, 198 byte-unique images, 396 observer calls, bitwise parity with all original masks and zero original visible score discrepancy. 279,936 crossed comparisons, 166,818,000 directed evaluations per pass, 2,953 point hits in 5,184 requests. Maximum verification error below 9.59e−7, identical flags. The alphabet reuses the two archived verification arrays, error below 9.35e−7. Through summary 128.55 s, peak RSS 459,116 KiB.

[C2](../../../RIVAL_SUPPORT.md) tests whether a change to the rival's physical support can prevent pruning while retaining separation from the other two identities. Compare both edits separately and together, including allocation of the same length to different ends, equal-area side protrusions and placement. Preserve all thresholds, the complete observer and original rejections. No inference about autonomous generation or reading.
