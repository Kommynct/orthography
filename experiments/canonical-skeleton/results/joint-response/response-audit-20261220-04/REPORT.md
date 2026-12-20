# D3b. One edit cleared every conflict involving the edited glyph

**Completed 20 December 2026. Protected progress, no feasible group.** Closing the first arch cleared 12,473 failing comparisons without creating any. The remaining 6,550 failures all involve unchanged glyphs. The link reached the lowest failure count and peak score possible with the other three glyphs fixed on this grid. Every trial rolled back. Keep tangent continuation as a tested operation on this exposed example. Close the fixture.

[Public run](https://github.com/Kommynct/orthography/actions/runs/50626134363) · [D3 failure and inputs](../response-audit-20261220-03/REPORT.md) · [Frozen decisions](../../../JOINT_REPAIR_CHECK.md) · [Recovery](../../../JOINT_REPAIR_RECOVERY.md) · [Summary](summary.json) · [Detailed results](control.json)

## All six groups

[Gallery with offsets and witnesses](GALLERY.md) · [Filled](controls.png) · [Generating axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Worst visible matches](witnesses.png)

Each group has 39,210 rows. Every pair contributes one generating-axis row and six visible channels across 33 × 33 independent placements. Each score is the larger maximum across both directions and all 1,200 transforms. Scores above .74 fail. Row counts describe dependent measurements of four anonymous shapes.

| Group | Failed rows | Cleared | Newly failed | Highest score | Support misses | Protected progress |
|---|---:|---:|---:|---:|---:|---|
| [Start](start-guards.json) | 19,023 | — | — | 0.997248 | 2 | — |
| [Translation](rigid-guards.json) | 18,952 | 525 | 454 | 0.997020 | 1 | No |
| [Exact split](split-guards.json) | 19,023 | 0 | 0 | 0.997248 | 2 | No |
| [Deformation](deform-guards.json) | 19,639 | 0 | 616 | 0.999236 | 0 | No |
| [Signed addition](signed-guards.json) | 6,551 | 12,472 | 0 | 0.987228 | 0 | Yes |
| [Tangent link](link-guards.json) | 6,550 | 12,473 | 0 | 0.876381 | 0 | Yes |

All six passed the bounded physical, nine-position, topology and orbit checks. Support was evaluated separately. On the starting arch the apex survived all six stages. At 24 px, offsets 11 and 13, the minimized masks each acquired two junction pixels absent from the raw extraction. The terminal count remained two. The split repeated this loss. Translation had one miss at offset 24. D3 requires a valid source and full destination support for progress. The source's separate support losses remain recorded.

## Why the edit helped

Both closure methods kept one component and one hole through all six stages in all 99 size and placement combinations of the edited glyph. The filled regions had zero measured symmetric difference. The [signed](signed-audit-pixels.npz) and [linked](link-audit-pixels.npz) 33-position archives are byte-identical. The link clears exactly one additional comparison, the generating axes of 0 and 1. Signed fill leaves the original axis open. Treat the visible improvement as shared. There is no evidence here that the link is visually superior or necessary.

The split and start observation archives also match byte for byte. Yet the direct generating-axis peak increased from 0.987228 to 0.991503 on subdivision. No flag flipped. This fails family preservation and reinforces [A3](../response-audit-20261217-10/REPORT.md). Keep certified coordinate changes tied to the physical source and retain direct checks. Translation shows why counting net gains alone would admit regressions.

## Why the group failed

| Pair, zero-based | Start failures | Link failures |
|---|---:|---:|
| 0, 1 | 6,535 | 0 |
| 0, 2 | 0 | 0 |
| 0, 3 | 5,938 | 0 |
| 1, 2 | 0 | 0 |
| 1, 3 | 6,535 | 6,535 |
| 2, 3 | 15 | 15 |

Unchanged pairs had zero score drift on both paths. The remaining worst match is the second arch against the short stroke at 14 px minimized, offsets 9 and 26, transform 960 with scales 1.50 and 0.67. The [index](index.json) records both phases and the transform grid. The worst excess over .74 fell from 0.257248 to 0.136381. All three families improved. The lower bound of 152 failures on the original five-position table expands to 6,550 on the full grid.

The starting graph's only minimum vertex covers are {0, 3} and {1, 3}. After the link, only slot 3 touches every remaining conflict by itself. This necessary condition says nothing about whether an edit there can succeed. Retire the exposed group from further edits.

## Verification and cost

[Source](https://github.com/Kommynct/orthography/commit/d78df62e177b6fb04ad241466afc24e7581d3f5b) · [Request](https://github.com/Kommynct/orthography/commit/d24b6fdc96f132a2b36b7c8e9e6acd550e621fc5) · [Archive](https://github.com/Kommynct/orthography/commit/87accd9101974f27e43d66ea53248b067ff84e3a) · [Runtime](provenance.txt) · [Tests](tests.log) · [50-file manifest](SHA256SUMS)

The public Ubuntu 24.04 x64 runner used CPython 3.13.5 and the locked runtime. All 187 tests passed in 39.008 s, including the saved point-tracing regression. [Archive verification](archive-verification.json) rechecked 470,520 D3 replay rows and 16 rollbacks from persisted products. The original D3 execution remains failed. The recovery restored the frozen states without regenerating the proposal. All five-position overlaps agreed exactly. The full starting observation archive matched D3.

[Independent verification](verification.json) checked 235,260 new rows and five moves. Primary and independent maxima and selected winners agreed to 1.12e−15 or better, with identical flags. Each path evaluated 322,956,000 directed transform scores, with 3,498 cache hits in 4,776 requests. Primary scoring took 55.022 s and independent scoring 48.799 s. Diagnostic time was 246.107 s, peak RSS 593,068 KiB, with 792 observations and 2,376 masks of each kind. All five final checkpoint files match the original bytes. These checks share the optical inputs. They establish bounded arithmetic and transaction behavior. General curved affine certification and human reading remain open.

## Decision

Move to a disjoint **physical feasibility control** before comparing proposers. Freeze a fresh four-slot start and two specified changes, then independently audit the unchanged group, each change alone and both together. Require coverage of failed pairs, unchanged passing rows, full destination support, all guards and fresh verification. Compare both sequential paths with the direct joint transaction. A feasible joint endpoint alone cannot show that simultaneous action was required. If no endpoint qualifies, record the bounded failure and its earliest cause. Keep reference solutions away from future proposers. No optimizer, alphabet or scale increase.
