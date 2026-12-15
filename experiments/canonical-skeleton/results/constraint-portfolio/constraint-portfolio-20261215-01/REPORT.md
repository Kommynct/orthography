# Phase229 — complete generating-axis pass, not qualification

[Run 49517784263](https://github.com/Kommynct/orthography/actions/runs/49517784263), request 1a6dac246dae097d9ef1e394998a8c69bed0d67d. 89/89 tests. [Summary](summary.json). Five rounds including birth, three final retained trajectories, selected ID 17.

| Metric | Phase228 | Phase229 selected |
| --- | ---: | ---: |
| Nominal visible violations | 6/36 | 2/36 |
| Independent-phase violations | 119/900 | 88/900 |
| Worst independent phase | .774728 | .832659 |
| Nine-phase audit violations | 370/2916 | 278/2916 |
| Worst nine-phase audit | .781386 | .836063 |
| Generating-axis rows | 1/3 violations | 0/6 violations |
| Generating axes present | 3/4 | 4/4 |
| Cohesive bodies | 2/4 | 4/4 |
| Legacy physical flags | 7 | 2 |
| Counters | 0 | 1 |

Zero physical exploration flags, zero phase topology mismatches, zero detected exact affine duplicates; minimum affine residual .267281. Nominal/phase remeasurement within 1e-6. Axis worst .739536. No formal structural feasibility: two regularity flags and phase violations. Alternative retained ID 16 has 73/900 phase flags, .794288 worst, but a missing axis. ID 15 has one legacy flag, 286/900 phase flags, one axis violation. Portfolio recovers simultaneous axis and cohesion competence without topology quotas but does not resolve all constraints.

Actual [selected filled](final-group/controls.png), [axes](final-group/generated-axes.png), [raw](final-group/raw-controls.png), [minimized](final-group/minimized-controls.png), [phase-minimized](final-phases-minimized.png) inspected. Two branched shapes resemble each other under affine-normalized skeleton comparison. First loses a branch in some minimized phases despite unchanged component/counter topology. Fourth retains signed lobes with .311435 sweep discrepancy and 1.962356 physical correspondence RMS. Counter stable. Identities 0 and 2 legacy flags solely per-cubic shortest length (.592614 and .267857); coherent path lengths all >=2.65. Graphs have 18 and 12 cubics, respectively. Single adjacent-pair compaction insufficient. Round4 shortlisted four combinations with identical hard response profiles, varying only center and other preferences. [Phase230](../../../WHOLE_PATH_RESTORATION_PROTOCOL.md) repairs these mechanisms. No old candidate initialization or larger inventory.
