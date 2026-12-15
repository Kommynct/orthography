# Structural performance — validated optical backend

[Run 49554533573](https://github.com/Kommynct/orthography/actions/runs/49554533573), request 13d6d9064830f483f48e7c3dfbee3775f5e5a105. [Exact summary](summary.json). 116/116 tests in 18.429 s. Four public CPU workers available. Original Phase234 run 49548978579 cancelled by user after ~20 min (112/112 tests, initial construction completed, restoration rounds1/2 375.8/388.4 s), no result archive.

Matched fresh empty-state birth options: 61 initial, 77 expanded, 80 attempts, three options failed extraction/phase measurement. No synthesis, independent admission, historical seeds, or selected inventory. All 1200 transform rows generated before exact bit-equivalent raster deduplication. Full original optical score and witness parity: zero error, zero changed flags, zero changed witness rows in both tables. All 28 original/parallel affine pair reports identical, zero error, including cached repeat.

| Matched stage | Baseline s | Optimized s |
| --- | ---: | ---: |
| First optical | 61.6097 | 31.3812 |
| Expanded optical | 84.3838 | 43.0894 |
| Affine including process startup | 2.0503 | 4.6838 |

Optical 1.9604x, expanded 1.9583x, combined measured scoring/affine 1.8703x. Serial affine is faster on this particular workload, so use original cached serial fitting in the resumed Phase234; retain parallel implementation for possible future separately measured workloads. Optical backend approved for bounded exploration with original uncached verification of every shortlisted group and final independent audits. Performance is not an end-to-end construction measurement: excludes materialization (49.6981 s), CI setup, selection, shortlist verification, galleries and archive costs. Expanded cache reuse substantial (e.g. 303 of 383 14/raw centered arrays reused, 91,809 directional maxima preserved). No claim of universal speedup or exact parity for all possible geometry. Continue stage profiling.

Actual local benchmark [filled proposals](proposals-0.png), [axes](proposal-axes-0.png), raw [14](proposal-raw-14-0.png)/[18](proposal-raw-18-0.png)/[24](proposal-raw-24-0.png), minimized [14](proposal-minimized-14-0.png)/[18](proposal-minimized-18-0.png)/[24](proposal-minimized-24-0.png). These are workload controls including rejected options, not an inventory. Many birth shapes simplify to lines/bends or lose secondary structures; no qualification inferred.

User explicitly requested continuation following the completed benchmark. [Optimized Phase234](../../../EIGHT_IDENTITY_SCALING_PROTOCOL.md) starts eight empty anonymous states again under same frozen geometry/phase/search/affine budget, no canceled-run or benchmark geometry seeds. Unique new request and result directory. No automatic retry, formal relaxation or scale-up.
