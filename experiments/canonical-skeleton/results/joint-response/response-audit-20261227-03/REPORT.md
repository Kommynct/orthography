# D7c. The new junction survives but breaks 1,000 passing comparisons

[Protocol](../../../FORK_REPAIR.md) · [Precision](../../../FORK_REPAIR_PRECISION.md) · [Preflight](../../../FORK_REPAIR_PREFLIGHT.md) · [Source](https://github.com/Kommynct/orthography/commit/4a910c1ca75b05fdb189d2279a96f5d60f87181d) · [Request](https://github.com/Kommynct/orthography/commit/6071f359e702b49076190e7842c8691f8331128b) · [Run 52037947874](https://github.com/Kommynct/orthography/actions/runs/52037947874) · [Archive](https://github.com/Kommynct/orthography/commit/5ef304d57ac242ef63b5fcd4c8b55260810e79f3) · [Manifest](SHA256SUMS)

**Reject both groups.** The right terminal becomes a second three-way junction in every matched extraction. Yet 164 comparisons between the fixed junction and the segment already exclude complete repair by any edit of slot 0. The bifurcation also breaks 1,000 passes against the segment. Neither a measurement change nor a proposal search is justified.

![Start above end. Slots are the changing fork, centered junction, segment and loop.](controls.png)

[Generating axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Both groups at all placements and pair overlays](GALLERY.md) · [All row identities](index.json) · [Decision](control.json)

## Where the repair stops

Each group has 39,210 comparisons. Each pair has one axis and six visible channels at 33² independent placements. Both groups pass the physical, legacy, export, topology, supported equivalence and relationship checks with no missing views. The [restart](restart.json) confirms increased area, the new limbs, five connected chains and the extra terminal and hub across 198 matched views. The exported symmetric difference is 20.9444 square cell units.

| Pair | Initial failures | Final failures | Final axis | Final peak |
|---|---:|---:|---:|---:|
| [0–1](pair-0-1.png) | 6,535 | 530 | .687751 | .772781 |
| [0–2](pair-0-2.png) | 0 | 1,000 | .699650 | .760032 |
| [0–3](pair-0-3.png) | 0 | 0 | .476826 | .542062 |
| [1–2](pair-1-2.png) | 164 | 164 | .685261 | .753006 |
| [1–3](pair-1-3.png) | 0 | 0 | .297662 | .343518 |
| [2–3](pair-2-3.png) | 0 | 0 | .335506 | .378963 |
| **Total** | **6,699** | **1,694** | | |

All six axes pass at the endpoint. The original nine-offset visible rows go from 489 to 101 failures, including 90 newly failed passes. The remainder go from 6,209 to 1,593 with 910 new failures. The first five-offset visible subset goes from 150 to 22. Of 13,070 passing incident rows, 1,000 fail afterward. All 6,005 repairs involve 0–1. Each family excess falls, and overall excess drops .218335. Protection still fails. The [isolated result](state.json) matches the original bytes exactly. Fixed score drift is zero.

- [Repair](repaired.png). The worst initial 18 px minimized comparison at placements 27 and 2 drops from .991116 to .736544. The direction changes. Yet the new worst 0–1 row scores .772781 at 14 px minimized, placements 18 and 32. The compressed pair of junctions overlaps the centered junction.
- [Lost pass](lost.png). Row 7294 goes from .666655 to .760032. Transform 984 aligns the bridge with the segment. All 1,000 losses occur on raw skeletons, 896 at 14 px and 104 at 18 px. The 164 fixed failures are also raw, 68 at 14 px and 96 at 24 px. A change confined to minimization cannot clear these comparisons. The overall endpoint contains 77 more raw failures on 0–1 and 453 minimized failures on that pair.
- The full placement panels show the two hubs and a continuous bridge. No nominal or offset diagram rescues the rejected edge. The [winning records](measurement.json) identify particular witnesses. They do not establish necessity of a particular transform. Of 156,840 directional maxima, 32,872 have multiple exact winners and 44,940 have multiple transforms within 1e−12. Across states 18,527 reduced winners change transform or direction and 3,235 change direction.

## Verification and next decision

[223 tests](tests.log) passed in 63.974 s. [Provenance](provenance.txt) records attempt 1 on public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and the locked CPU runtime. [196 seconds](elapsed-seconds.txt) excluding tests. Primary 95.526 s, 503,060 KiB peak, including 42.753 rendering, 21.771 guards and 30.596 scoring. Restart 89.349 s, 538,360 KiB, including 41.822 rendering, 22.922 guards and integrity, 24.605 scoring. Across two passes 528 placements and 1,584 masks of each kind. Each scorer reused 704 of 1,592 point requests and computed 156,048,000 directed transform scores. [Verification](verification.json) covers 156,840 directional maxima and as many primary selected scores. Maximum errors 2.39e−15 and 2.50e−15 or less, identical flags. The common rendering and extraction path remains a limitation. [D7](../response-audit-20261227-01/REPORT.md) and [D7b](../response-audit-20261227-02/REPORT.md) remain failed.

Close and retire this exposed edge. It shows that incidence retention alone cannot protect score margins. Test [a new enclosed space with an external stem](../../../ENCLOSURE_REPAIR.md) against an open arc, a junction and a simple cycle. Keep all vetoes. No claim beyond this diagnostic domain.
