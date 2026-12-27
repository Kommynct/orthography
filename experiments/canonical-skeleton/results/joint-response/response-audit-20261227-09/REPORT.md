# D13. Both openings survive, but four fixed comparisons fail

[Protocol](../../../DIVIDE_OPENING.md) · [Source](https://github.com/Kommynct/orthography/commit/60d0abc520455abf1000c9437207711521e30b4d) · [Request](https://github.com/Kommynct/orthography/commit/5386a3a9fdc70dcd04e5c028908a4d307d0295e8) · [Run 52045913219](https://github.com/Kommynct/orthography/actions/runs/52045913219) · [Archive](https://github.com/Kommynct/orthography/commit/96440c66c09ff62aad4b7d1cd02ca700f9637a38) · [Manifest](SHA256SUMS)

**Reject and roll back.** All 6,535 incident failures clear. Every one of the 13,070 incident passes survives. Two separate exclusions remain. At 14 px the optical footprint still reaches the old rails in 31 of 33 placements. The unchanged pair 1–2 fails four minimized rows. Either exclusion blocks repair.

![Before and after division of the opening](controls.png)

[Axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Gallery](GALLERY.md) · [Rows](index.json) · [Control and checkpoint](control.json)

## Evidence on the split

[Initial](start-guards.json) and [final](end-guards.json) programs pass local, legacy, physical, continuous and supported exact checks. Both envelope bounds, fine and exported paths confirm increased area, changed center occupancy and vacated rail midpoints. Area rises from 59.5010 to 65.5275. Symmetric difference 34.1314. The four outer cubic spans remain identical. Both new holes survive every optical stage. Every one of the 198 final extractions has both junctions, two correctly attached return paths and a bridge. No additional visible loss in the panels.

The one-unit vacancy test asks a different question. In 27 small placements at least one old rail midpoint is within one unit of thresholded filtered ink. Four more first violate vacancy after normalization. Two survive. Each failure affects both paired skeleton observations. All **62** count, even though the skeletons themselves show the intended change. No such loss at 18 or 24 px. Topology alone cannot establish the required open space.

## Independent fixed conflict

| Pair | Initial failures | Final failures | Final axis | Final peak |
|---|---:|---:|---:|---:|
| [0–1](pair-0-1.png) | 0 | 0 | .644251 | .664820 |
| [0–2](pair-0-2.png) | 0 | 0 | .562861 | .628082 |
| [0–3](pair-0-3.png) | 6,535 | 0 | .669491 | .732077 |
| [1–2](pair-1-2.png) | 4 | 4 | .622305 | .741977 |
| [1–3](pair-1-3.png) | 0 | 0 | .283140 | .353587 |
| [2–3](pair-2-3.png) | 0 | 0 | .437567 | .528148 |

[Row 15378](repaired.png) drops from .966763 to .703256 at 18 px raw. [Row 21265](witnesses.png), 14 px minimized, matches slot 2 at offset 9 to slot 1 at 17 under transform 652. It reaches .7419767295 on fully supported views. All four fixed failures fall outside the first nine offsets. Fixed drift zero. Axis failures go from one to zero. Visible failures go from 150 to zero within the first five, 486 to zero within nine and 6,052 to four elsewhere. All family excesses fall, overall by .224786. No protected progress under the support rule. [Result](state.json) equals the original bytes.

## Verification and next action

[243 tests](tests.log) passed in 56.058 s. [Provenance](provenance.txt) records attempt 1, public hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked wheels. [180 s](elapsed-seconds.txt) excluding tests. [Primary](primary-cost.json) 83.693 s, 503,272 KiB peak, including 23.273 rendering, 21.131 guards and 38.965 scoring. [Restart](restart.json) 85.100 s, 538,852 KiB, including 22.104 rendering, 23.810 guards and integrity and 39.186 scoring. Two passes total 528 placements and 1,584 of each mask type. Each scorer reused 657 of 1,592 point requests and evaluated 173,019,600 directed transform scores.

[Verification](verification.json) reproduced 78,420 rows, 156,840 directional maxima and selected scores within 2.23e−15 with identical flags. 13,415 exact and 27,112 near ties within 1e−12. No direction gap within tolerance. 19,605 reduced winners change, including 6,456 directions. Shared renderer and extraction remain limitations.

Retire this fixture. Put the projecting cycle in the edited slot, preserving a stroke and [opening its chord](../../../OPEN_CHORD.md) into a single broad cavity. That tests a new physical mechanism and makes both the fork and twin openings direct rivals of the change. Keep the old placement and vacancy checks binding.
