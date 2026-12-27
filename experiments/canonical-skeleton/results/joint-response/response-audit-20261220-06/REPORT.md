# D5. Both edits separate the edited pair. The straight rival still blocks every group.

[Protocol](../../../BRANCH_FEASIBILITY.md) · [Source](https://github.com/Kommynct/orthography/commit/cc8b32d0eb9cde32bffcf3e9129f55cd3ee1164c) · [Request](https://github.com/Kommynct/orthography/commit/5bdc05df79fba91cb12811144ebe5815dfcd1402) · [Run 50636561075](https://github.com/Kommynct/orthography/actions/runs/50636561075) · [Archive](https://github.com/Kommynct/orthography/commit/649f32e75132b57688506aa926cbc50ab671fe0a) · [Gallery](GALLERY.md) · [All transitions](control.json) · [Breakdown](breakdown.json) · [Hashes](SHA256SUMS)

**Finite negative.** No feasible endpoint, protected move, qualified single edit, coupled repair or replacement. The same 6,460 rows fail in every state. Group 11 reaches that lower bound. Even restoring every missing feature without changing scores would leave all four states infeasible.

![D5 actual ink, rows 00, 10, 01, 11. Slots 0 to 3 show corner or junction, bend, segment and oval.](controls.png)

[Generating axes](generated-axes.png) · [Raw 14, 18 and 24 px](raw-controls.png) · [Minimized 14, 18 and 24 px](minimized-controls.png) · [All 33 offsets, before and after and pair witnesses](GALLERY.md)

## All four outcomes

Each row below covers 39,210 comparisons. All physical, legacy, topology, region and supported exact guards passed. Every pair with the oval passed throughout. Slots 0 and 1 cover all initial failures. Neither slot alone covers them. The start contains a triangle of conflicts.

| State | 0–1 failures | 0–2 | 1–2 | Total | Overall peak | Failed axes | Support misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| [00, start](00-guards.json) | 6,535 | 6,535 | 6,535 | 19,605 | .999476 | 3 | 3 |
| [10, branch](10-guards.json) | 438 | 33 | 6,535 | 7,006 | .998989 | 1 | 0 |
| [01, bend](01-guards.json) | 6,535 | 6,535 | 6,427 | 19,497 | .997267 | 2 | 5 |
| [11, both](11-guards.json) | 0 | 33 | 6,427 | 6,460 | .870913 | 0 | 2 |

The initial 0–1 block has **zero passing rows**. This realized control therefore cannot show a coupled pass conflict, even hypothetically with a feasible finish. Of 6,535 shared rows, 6,097 clear with the branch alone and 438 clear only with both changes. The largest absolute mixed difference is .279675 on both calculations. A nonzero interaction does not establish a necessary joint transition.

| Edge | Passing at risk | Repairs | New failures | Peak excess decrease |
|---|---:|---:|---:|---:|
| 00 → 10 | 6,535 | 12,599 | 0 | .000487 |
| 00 → 01 | 6,535 | 108 | 0 | .002209 |
| 10 → 11 | 12,632 | 546 | 0 | .128077 |
| 01 → 11 | 6,535 | 13,037 | 0 | .126354 |
| 00 → 11 | 13,070 | 13,145 | 0 | .128563 |

All five edges protect the scores. Every family peak excess decreases and both calculations exceed the required overall gain. All fixed scores have zero drift. Both sequential orders reproduce the direct export. The [edit confirmations](restart.json) fail, so all five independent checkpoint files return byte-for-byte to their own starting states. No support waiver or retrospective revision.

## Earliest losses

All five distinct failures first occur after raw extraction. Repeated appearances in other groups follow the same unchanged geometry.

- The original corner loses vertex proximity at 14 px offset 11. At 18 px offsets 19 and 31 the minimized graph has two unexpected junction pixels despite retaining two tips. All branch destination views in 10 pass. The starting incidence prevents confirming the terminal increase in two matched views.
- The deep bend at 14 px offset 8 develops two unexpected junction pixels. At offset 21 it has one junction pixel and three tips. The latter leaves one matched depth undefined. All five losses retain component and hole counts. Probe, incidence, depth and topology answer different questions.

## Independent score obstruction

All three axes of the failing triangle clear in 11, with a maximum of .725518 across all six axes. Of 6,534 visible [bend–segment comparisons](pair-1-2.png), 6,427 fail. The 14, 18 and 24 px counts are respectively 1,089, 1,039 and 1,034 raw and 1,089, 1,087 and 1,089 minimized. Of these failures 6,361 have both observations supported. The remaining 33 [junction–segment failures](pair-0-2.png) are all supported 18 px minimized comparisons. Repairing only minimization cannot clear the 3,162 raw failures.

![Worst transformed source in blue and target in orange for each group](witnesses.png)

At the peak, a 14 px raw bend at offset 24 maps onto the segment at 31. [Transform 984](index.json) scales by 1.5 and .67 with reflection. Its score is .8709127131. The junction peak also uses an extreme ratio. This identifies winning transforms only. Alternative transforms may still violate .74. Recompute maxima over nested subsets, separate substitution of either operand and trace the five losses before another physical design. Keep all vetoes. Retire this exposed fixture from construction and hidden tests.

## Cost and verification

[207 tests](tests.log), 40.288 s. [Provenance](provenance.txt) records attempt 1, public GitHub-hosted Ubuntu 24.04 x64 image 20261129.29.1 and CPython 3.13.5. [Experiment wall](elapsed-seconds.txt) 215 s excluding tests. [Primary pass](measurement.json) 107.053 s, 538,032 KiB peak, with 54.999 s rendering and extraction, 24.108 s guards and 27.581 s scoring. [Restart](restart.json) 98.563 s, 555,180 KiB, with 54.106 s rendering and extraction, 24.839 s guard and integrity checks and 19.618 s independent scoring.

Across both passes 1,056 renders and 3,168 masks of each kind. Each scorer reused 2,167 of 3,184 point requests and evaluated 205,371,600 directed transformations. [Independent check](verification.json) covered 156,840 rows and five moves. Maximum and selected-winner errors were 1.67e−15 and 1.89e−15 or less. [Decision](summary.json) .917 s, 403,896 KiB. Independent final verification including breakdown .317 s, 425,908 KiB. These are engineering results on one supplied control. Autonomous construction and learned reading remain untested.
