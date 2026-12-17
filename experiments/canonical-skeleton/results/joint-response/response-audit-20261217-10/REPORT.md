# A3. Sampling caused both isolated crossings and all 18 arch repairs

[Protocol](../../../PARTITION_ATTRIBUTION.md) · [Source](https://github.com/Kommynct/orthography/commit/13a780b4630931be734671ab213d2e2649b098d5) · [Request](https://github.com/Kommynct/orthography/commit/64c97bde39b93f2f10f8f5e243750a0168dbaa3c) · [Run](https://github.com/Kommynct/orthography/actions/runs/50132770873) · [Archive](https://github.com/Kommynct/orthography/commit/2ba79d37620f18a3a112d197de782ac4396f5b6d) · [Results](summary.json) · [Tests](tests.log) · [Provenance](provenance.txt) · [Manifest](SHA256SUMS) · [Gallery](GALLERY.md)

**Proceed to fresh structural interventions.** The two [A2](../response-audit-20261217-09/REPORT.md) transitions against fixed rivals were both generating-axis rows. The earlier [arch](../response-audit-20261217-08/REPORT.md) cleared 18 visible rows because the first half used a coarser disk polygon. All 18 came from one arch offset. No group qualified. Keep the original checks, including the short-edge and speed vetoes.

![Matched rows and their actual maximizing witnesses](turnover.png)

## Axis sampling

The isolated P line versus junction moved from .718259 to .741544 and the isolated Q bend versus junction from .741371 to .728408. Neither crossing required a change in maximizing transform. Splitting all four together moved these same rows to .735078 and .755467. Only P changed its winning transform in that joint comparison. The microscopic edits exactly reproduced the isolated split scores.

| Sampling on the unedited split | P line versus junction | Q bend versus junction | Largest P axis shift | Largest Q axis shift |
|---|---:|---:|---:|---:|
| Every child independently | .741544 | .728408 | .023827 | .031660 |
| Drop only repeated new endpoints | .718259 | .734323 | .003102 | .012859 |
| Space once along each combined chord grid | .718259 | .741280 | .000046 | .000091 |
| Evaluate children at original parameter grid, then space | .718259 | .741371 | 0 | 0 |

The last two columns cover the four isolated and one simultaneous comparisons against source in each panel. The same maxima held for microscopic edits. Removing one repeated endpoint restored P. Q additionally needed spacing over the original edge to recover the flag. Only evaluating the actual children at the original 97 positions recovered every measured axis score. The last method still responded to genuine broad handle and junction changes. The largest isolated shifts against the corresponding split were .058376 and .047108 in P and .014470 and .063915 in Q. The radius and signed cut left the generating axis unchanged while altering visible skeletons. See [P](P-effects.json), [Q](Q-effects.json), [P points](P-points.json), [Q points](Q-points.json) and [original panels](../response-audit-20261217-09/GALLERY.md).

This finite grid is a control for known lineage. A short real feature could fall between samples. No equivalence certificate or replacement for the direct comparison follows. The visible rows in this part were reused, so the zero axis residual says nothing about visible invariance.

## Arch export

![All five arch arms and original rivals](controls.png)

Each half had 32 adaptive leaves at every offset. Both original-resolution exports (10 segments per quadrant on each half) exactly matched original nominal support under overlay, every raster, every mask and every visible score. Grouping hulls within halves first had zero measured effect at either resolution. Using local resolutions 9 and 10 reproduced the same .02644749 square-unit support difference, 665 changed raster entries, 90 changed mask entries, 81 changed visible scores and 18 apparent repairs under both union orders. The source and native split endpoints replayed the archived scores exactly.

Every cleared row compared the arch at (+.05,0) with the straight stroke at one of nine offsets, once raw and once minimized at 24 px. These are correlated observations of one event. In the [optical trace](grouped-local-observations.json) two changed threshold pixels became five raw and 83 minimized differences there. Compare the second row, second triplet in [original resolution](grouped-root-minimized.png) and [local resolution](grouped-local-minimized.png). At straight offset 7 the [raw winner](turnover.json) changed from transform 996 at .760074 to 972 at .709325. The largest visible score change anywhere was .062874 against the branch. The peak stayed .835932 at 14 raw, with 933 failures at original resolution and 915 at local resolution. All five groups passed their other checks. [Axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Peaks](witnesses.png).

## Verification and next decision

Public hosted Linux x64, attempt 1, pinned CPython 3.13.5 and verified lock. 125 tests passed. Both prior manifests, endpoint flags, winner scores and five-offset overlaps checked. The [arch table](nine.npz) covers 73,050 entries. Directional evaluations were 1,009,200 for P, 1,228,800 for Q and 8,443,200 for the arch, with 23/52, 20/52 and 890/1,100 cache hits. Independent float64 maximization and witness replay used the same counts in .94, .98 and 6.84 s. Error below 8.46e−7 with identical flags. [Arch verification](verified.npz) · [P verification](P-axes.npz) · [Q verification](Q-axes.npz). Shared upstream observations limit the independent check. 72 observation renders, 216 raw and 216 minimized masks. Through summary 37.66 s, peak 444,812 KiB.

Carry forward the source, unedited split and actual child whenever refinement is involved. Separate axis sampling and disk resolution from structural changes. Use matched geometry and fixed resolution where possible. Do not assume this midpoint result transfers to other partitions, radii or adaptive leaf patterns. Test whether intended branch, junction, counter and component relationships survive export and both extraction stages across offsets, then test them against all rivals. Preserve the distinction between program incidence and visible structure. No solver choice, reading inference or change to .74.
