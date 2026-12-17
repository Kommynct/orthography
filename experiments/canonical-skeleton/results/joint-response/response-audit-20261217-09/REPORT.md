# A2. A retained physical program handles pure splits. Edited children still inherit artifacts.

[Protocol](../../../REFINEMENT_CONTROLS.md) · [Source](https://github.com/Kommynct/orthography/commit/4f2d9f85ed8b43a1b94688bab40bec934be5a488) · [Request](https://github.com/Kommynct/orthography/commit/8f36dae13c379879c358ca5b7f4312f1870eb7dc) · [Run](https://github.com/Kommynct/orthography/actions/runs/50127822829) · [Archive](https://github.com/Kommynct/orthography/commit/64245b18fdec0da0790bc09e96aad8e763b6b353) · [Tests](tests.log) · [Provenance](provenance.txt) · [Hashes](SHA256SUMS) · [Full results](summary.json) · [Gallery, nine offsets and witnesses](GALLERY.md)

**Keep both comparisons for edits.** An isolated one-step perturbation of a bend appeared to clear a failing comparison. An isolated radius perturbation appeared to break a passing one. In each case the same change was already present on the unedited split. Both effects disappeared in the simultaneous comparison. No group qualified.

![All eight measured groups, including rejections](controls.png)

## What the replay established

[Archived regression](archive-check.json) recognized 16/16 earlier coordinate refinements. The speed and physical shortening controls stayed distinct. On two related fresh mathematical panels [exact replay](routes.json) recognized 8/8 pure splits and kept all 16 changed programs, including eight single binary64 steps. The controls cover one midpoint in P and successive noncentral splits in Q. The four columns vary a handle, a knot radius, a shared junction and a signed cut.

For certified refinements the trusted parent supplies the original program, measurements and vetoes. The zero measurement change follows from using the same table entry. It establishes a reproducible routing decision only. Direct child measurements are still partition dependent. Both the slow line and the one-unit branch remained vetoed on the retained Q source. A changed child receives every direct check. No short-edge or speed restriction was relaxed. No general equivalence detector was tested.

## Direct simultaneous measurements

Each comparison uses all six axis and 2,916 visible rows. Changes exceed 1e−6 in absolute score against that panel's source. Turnover uses >.74 with no slack. The guard column excludes the score ceiling.

| Arm | Guards | Changed | Repaired | Newly failed | Failed | Peak |
|---|---|---:|---:|---:|---:|---:|
| P source | pass | 0 | 0 | 0 | 647 | .991482 |
| P split | pass | 60 | 0 | 0 | 647 | .991482 |
| P micro | pass | 60 | 0 | 0 | 647 | .991482 |
| P broad | pass | 2,922 | 146 | 38 | 539 | .997791 |
| Q source | fail | 0 | 0 | 0 | 1,444 | .989718 |
| Q split | fail | 249 | 0 | 0 | 1,444 | .989718 |
| Q micro | fail | 249 | 0 | 0 | 1,444 | .989718 |
| Q broad | fail | 2,922 | 0 | 41 | 1,485 | .995126 |

Both microscopic arms exactly matched the scores of their respective unedited splits. This also held for all eight single-column changes against the three original rivals. All corresponding raw and minimized masks matched. The [P junction](P-micro-2-from-split.json) and [Q junction](Q-micro-2-from-split.json) still changed 10 and eight raster entries. Score equality cannot certify exact geometry. Compared with the source, the unedited splits alone shifted scores by up to .044096 in P and .063327 in Q. The [P bend](P-split-0-from-source.json) changed 517 raster entries, four raw and 32 minimized pixels. The [Q bend](Q-split-0-from-source.json) changed 1,001, 32 and 82. The line in each panel changed axis samples with identical ink.

## Genuine changes and interpretation

All eight broad changes altered exported support and both skeleton channels relative to the split. The signed cuts opened both counters while leaving the generating loops closed. Component and hole counts agreed with each exported region across its 54 views. In the [minimized chart](minimized-controls.png) the bend often collapses to an almost straight stroke at 14 px. The [worst match](witnesses.png) in every arm pairs it with the line at that size after transformation. See [axes](generated-axes.png), [raw](raw-controls.png), [P source offsets](P-source-audit-minimized.png) and [P broad offsets](P-broad-audit-minimized.png).

Against original rivals, the P junction alone repaired 126 rows and broke eight. The broad P radius broke seven, one already broken by the split. The Q bend lowered peak by .000309 without breaking a source pass, yet broke one pass relative to the split. Q still has invalid rivals. The simultaneous P edit reduced failure count while worsening the peak. Neither count nor an isolated score gain licenses a transaction.

## Verification and decision

Public hosted Linux x64, attempt 1, pinned CPython 3.13.5 and verified lock. 120 tests passed. Exact five-offset restart and 57,984 overlapping scores. All 187,008 [maxima](nine.npz) independently checked in float64 with [recorded winners](verified.npz) and [indices](index.json). Maximum error 8.37e−7 or less, identical flags. Verification shares the upstream observations. 448 renders, 1,344 raw and 1,344 minimized masks. Initial and full passes used 26,457,600 and 88,296,000 directed evaluations with 612/992 and 1,078/1,760 cache hits. Independent pass used 88,296,000 in 23.25 s. Through summary 145.71 s, peak 508,784 KiB.

Require the source, its matched unedited refinement and the actual edit for attribution. Preserve the original pass set and all vetoes. Keep inherited and newly caused changes separate, including adverse ones. Next isolate axis sampling and the earlier [arch export discrepancy](../response-audit-20261217-08/REPORT.md) against fixed rivals before testing new structural interventions. No new optimization, admission, general curved equivalence or reading inference.
