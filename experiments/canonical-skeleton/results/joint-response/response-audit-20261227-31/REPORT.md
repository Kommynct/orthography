# E7a · The openings survive filtering and fail the skeleton check

[Protocol](https://github.com/Kommynct/orthography/blob/c308f9a6501518cc9b37303f0396b09d536dc9f5/experiments/canonical-skeleton/SHARED_WALL_CHECK.md) · [Source](https://github.com/Kommynct/orthography/commit/c308f9a6501518cc9b37303f0396b09d536dc9f5) · [Request](https://github.com/Kommynct/orthography/commit/6bfbcc50c9db0d2116bf2536be6b1b8c843263a1) · [Run 52084810153](https://github.com/Kommynct/orthography/actions/runs/52084810153) · [Archive](https://github.com/Kommynct/orthography/commit/6469cadd0e4afb994a6f4dc02e2af477759e5c9d) · [Manifest](SHA256SUMS) · [Tests](tests.log) · [Runtime and inputs](provenance.txt)

[Empty](empty.json) · [Starts](starts.json) · [Seal](sealed.json) · [Held draw](transfer.json) · [Index](index.json) · [Search](summary.json) · [Turnover](changes.npz) · [Checks](verification.json) · [Transactions](transactions.json)

**Reject all five submissions. Stage 4 stays open.** Sharing the boundary kept both cavity probes clear on five new interventions. All five lost a counter by the raw skeleton test at every size and position. That loss coexists with two visible junctions and successful path matching. Neither the best supported development peak nor the decision improved from access to a wall. Other interventions helped B and C. The one distinct submission to pass the development screen failed the full audit. No new incumbent.

## Where the second opening went

[Full intervention](../../../SHARED_WALL.md) · [Earlier test failure](../response-audit-20261227-30/REPORT.md) · [Earlier bridge experiment](../response-audit-20261227-29/REPORT.md)

| Trial | Old tip length | Fitted sweep | Vacant radii | First failed probe | Complete groups / clear |
|---|---:|---:|---:|---|---:|
| [A 17](A/search/GALLERY.md) | 0.00 | 71.08 | 2.3344, 2.3306 | local visible_topology_instability / p0 14 raw topology | 8 / 0 |
| [A 18](A/search/GALLERY.md) | 5.62 | 72.00 | 2.3214, 2.3422 | local visible_topology_instability / p0 14 raw topology | 8 / 0 |
| [B 16](B/search/GALLERY.md) | 0.00 | 70.69 | 2.3541, 2.2831 | local visible_topology_instability / p0 14 raw topology | 8 / 0 |
| [B 18](B/search/GALLERY.md) | 0.00 | 71.50 | 2.3570, 2.3153 | local visible_topology_instability / p0 14 raw topology | 8 / 0 |
| [C 19](C/search/GALLERY.md) | 0.00 | 72.00 | 2.2909, 2.2771 | local visible_topology_instability / p0 14 raw topology | 8 / 0 |

The vacant radii are the two original physical probes from each new divided program. All ten centers remained empty in the unit neighborhood at all six stages, three sizes and two placements, 360 of 360 tests. In all 30 observations the component and counter counts were (1,2) from 112 px ink through filtering, normalization and threshold. Both extractions returned (1,1). The [raw masks](A/search/raw-controls.png) show a thin diagonal divider even on a counted loss.

* All 30 raw views retained both junction pixels and matched the three paths. Only 6 met the separate terminal and junction position test, respectively 1, 0, 3, 1 and 1 in table order. The [minimized views](B/search/minimized-controls.png) also met this incidence test six times and matched paths 23 times. The full incidence veto includes the topology test and therefore failed in every view.
* A17 at the displaced 24 px view and B16 at both 24 px views pass the standalone incidence and path tests on both extractions. The [counter routine](../../../skeleton_geometry.py) fills enclosed background with edge adjacency and labels that interior with corner adjacency. Two pockets separated by a one-pixel diagonal can then receive a single label. This is a testable explanation of the discrepancy. Count both ways on the stored masks before attributing the loss to this mechanism. It cannot account for the separate junction displacements or waive any failure.
* All seven changes to acyclic paths survived both development views. The two starts with two shared paths allow four factorial choices and 400 overall combinations without them. With one path the numbers are eight and 500. Restrict the same measured crossings and ranking, retaining the other new tags. The comparison says nothing about a separately optimized bridge.

| Start | Shared paths | Matched without / with access | All without / with access | Unfinished with a wall / could clear / could win |
|---|---|---:|---:|---:|
| [A](A/search/response.json) | 17, 18 | .735591 / .735591 | .735591 / .735591 | 213 / 0 / 0 |
| [B](B/search/response.json) | 16, 18 | .976542 / .976542 | .752828 / .752828 | 213 / 0 / 0 |
| [C](C/search/response.json) | 19 | .761320 / .761320 | .761320 / .761320 | 117 / 0 / 0 |

## Compatibility and missing comparisons

Independent A and B, C with A's basis and B's initialization, permutation P and historical H using A's exact collective activation. IDs are local to a start. Every draw, challenge, probe, grouping and result is retired.

| Start | Nominal / pivot / joint / extra cost | Total | Pivot → choice | Peak | Failures | Removed / new |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](A/search/response.json) | 378 / 216 / 450 / 243 | 1287 | 12, 5, 6, 11 → 12, 5, 6, 11 | .735591 → .735591 | 0 → 0 | 0 / 0 |
| [B](B/search/response.json) | 469 / 180 / 450 / 186 | 1285 | 4, 13, 6, 11 → 4, 17, 10, 19 | .976542 → .752828 | 25 → 8 | 25 / 8 |
| [C](C/search/response.json) | 420 / 198 / 450 / 225 | 1293 | 12, 13, 10, 7 → 12, 17, 10, 7 | .866614 → .761320 | 25 → 1 | 24 / 0 |

Costs count a comparison under 1,200 transforms in each direction. The first three waves, displaced pivot, matched additions and later purchases are separate. Each complete group has six axes and 144 independent visible crossings. The first 256 choices are prior, 369 others added. The 16 measured subsets around the pivot overlap these sets. The local column keeps nominal scores and requires two support views. Losses count only common measured choices.

| Start and alternatives | Groups | Nominal passes / measured | After support / screened | Fully clear / crossed | Local / crossing losses | Best crossed peak, all / supported | Unfinished / could clear / could win |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](A/crossings.npz) prior | 256 | 2 / 51 | 2 / 48 | 2 / 2 | 0 / 0 | .735591 / .735591 | 254 / 0 / 0 |
| [A](A/crossings.npz) matched | 16 | 1 / 16 | 1 / 16 | 1 / 16 | 0 / 0 | .735591 / .735591 | 0 / 0 / 0 |
| [A](A/crossings.npz) added | 369 | 0 / 41 | 0 / 41 | 0 / 16 | 0 / 0 | .735591 / .793150 | 353 / 0 / 0 |
| [A](A/crossings.npz) all | 625 | 2 / 92 | 2 / 89 | 2 / 18 | 0 / 0 | .735591 / .735591 | 607 / 0 / 0 |
| [B](B/crossings.npz) prior | 256 | 0 / 97 | 0 / 48 | 0 / 1 | 0 / 0 | .976542 / .976542 | 255 / 0 / 0 |
| [B](B/crossings.npz) matched | 16 | 0 / 16 | 0 / 16 | 0 / 16 | 0 / 0 | .878800 / .976542 | 0 / 0 / 0 |
| [B](B/crossings.npz) added | 369 | 0 / 32 | 0 / 32 | 0 / 19 | 0 / 0 | .752828 / .752828 | 350 / 2 / 3 |
| [B](B/crossings.npz) all | 625 | 0 / 129 | 0 / 80 | 0 / 20 | 0 / 0 | .752828 / .752828 | 605 / 2 / 3 |
| [C](C/crossings.npz) prior | 256 | 3 / 82 | 0 / 54 | 0 / 2 | 3 / 0 | .866614 / .866614 | 254 / 0 / 0 |
| [C](C/crossings.npz) matched | 16 | 0 / 16 | 0 / 16 | 0 / 16 | 0 / 0 | .761320 / .761320 | 0 / 0 / 0 |
| [C](C/crossings.npz) added | 369 | 1 / 42 | 1 / 42 | 0 / 17 | 0 / 0 | .761320 / .761320 | 352 / 1 / 6 |
| [C](C/crossings.npz) all | 625 | 4 / 124 | 1 / 96 | 0 / 19 | 3 / 0 | .761320 / .761320 | 606 / 1 / 6 |

Each pair entry is the best measured two-position peak with support on both members. Parentheses count uncompleted pair choices still possible under local tests. Joint requires all six pairs in a common locally supported group. Unfinished counts above give upper bounds on possible passes and on alternatives that could outrank the choice. The [full summary](summary.json) includes unfiltered minima, tag survival, extension to complete groups and the entire factorial.

| Measured minima | 0–1 | 0–2 | 0–3 | 1–2 | 1–3 | 2–3 | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](A/search/response.json) matched | .430007 (0) | .735591 (0) | .687581 (0) | .549526 (0) | .355531 (0) | .714878 (0) | .735591 |
| [A](A/search/response.json) all | .430007 (4) | .674649 (7) | .415990 (2) | .549526 (9) | .335106 (6) | .503483 (6) | .735591 |
| [B](B/search/response.json) matched | .403872 (0) | .976542 (0) | .363751 (0) | .357597 (0) | .691878 (0) | .338268 (0) | .976542 |
| [B](B/search/response.json) all | .403872 (12) | .368427 (5) | .363751 (7) | .357597 (5) | .518233 (6) | .338268 (2) | .752828 |
| [C](C/search/response.json) matched | .761320 (0) | .662827 (0) | .447320 (0) | .705675 (0) | .354872 (0) | .327498 (0) | .761320 |
| [C](C/search/response.json) all | .427754 (9) | .381113 (5) | .447320 (4) | .530924 (4) | .354872 (5) | .327498 (3) | .761320 |

* **[A](A/search/choices.png)** kept its pivot. Two earlier groups cleared the screen. No incomplete choice could clear or outrank. The best peak with a new tag was .735591 before support and .793150 after it.
* **[B](B/search/choices.png)** could not separate 0–2 in the supported factorial. Mixing new changes at 1 and 3 with the earlier fork at 2 removed all 25 flags and added eight elsewhere. Every pair cleared separately in the wider table. No completed quartet cleared.
* **[C](C/search/choices.png)** lost all three earlier nominal passes to local support. In the best (.722180) tag 15 lost minimized features at 14 px. In the next target (.727388) tag 6 lost filtered cavity clearance. A new projecting loop at 1 cut 25 flags to one, a generating axis. No matched choice cleared 0–1. All six pairs cleared separately in the wider set. Tags 12, 5, 18, 11 achieved .736377 nominally with both local views intact. The [purchase record](C/search/response.json) lacks the three displaced comparisons of tag pairs 5–12, 11–12 and 5–11. The .736377 lower bound cannot earn a pass.
* The independent reconstruction found no better fully measured choice skipped. The unfinished groups still able to win on B and C all exclude shared walls. Spending 450 units on a complete factorial buys an exact comparison even for local failures. For C alone six new edges incident on rejected tag 19 cost 150 units. Three nominal edges would have required 54 units to complete. This identifies a cost tradeoff, without assuming which group would have won with different purchases.

## Full audit and visual rejection

| Submission | Axis | Ordinary peak / failures | Held peak / failures | Additional axis samplings | Lost views |
| --- | ---: | ---: | ---: | ---: | ---: |
| [A](A/GALLERY.md) · [search](A/search/GALLERY.md) | .696209 | .789280 / 334 | .770032 / 182 | .669906 / .676394 | 3 |
| [B](B/GALLERY.md) · [search](B/search/GALLERY.md) | .752828 | .761193 / 1,537 | .762488 / 767 | .737109 / .742934 | 0 |
| [C](C/GALLERY.md) · [search](C/search/GALLERY.md) | .761320 | .761320 / 20 | .747556 / 9 | .743376 / .744474 | 4 |
| [P](P/GALLERY.md) · [search](P/search/GALLERY.md) | .696209 | .789280 / 334 | .770032 / 182 | .669906 / .676394 | 3 |
| [H](H/GALLERY.md) · [search](H/search/GALLERY.md) | .982528 | .998961 / 39,210 | .998635 / 39,210 | .984243 / .984752 | 192 |

The 148 archived PNGs include the full combination plates, rejected edits, axes, all filled and extracted views, loss panels and both grids of pair overlays. The ten duplicated worst-pair images agree with their pair files. Inspected the actual panels. These are the five sealed submissions in order.

![A](A/controls.png)
![B](B/controls.png)
![C](C/controls.png)
![P](P/controls.png)
![H](H/controls.png)

| Visible failures | First five | First nine | Remaining | New held failures |
| --- | ---: | ---: | ---: | ---: |
| [A](A/A-guards.json) | 4 | 10 | 324 | 9 |
| [B](B/B-guards.json) | 38 | 135 | 1,401 | 92 |
| [C](C/C-guards.json) | 0 | 0 | 19 | 4 |
| [P](P/P-guards.json) | 4 | 10 | 324 | 9 |
| [H](H/H-guards.json) | 900 | 2,916 | 36,288 | 0 |

First five and first nine are nested ordinary placement squares. Remaining ordinary failures lie outside the nine. New held failures are visible rows that passed on the ordinary grid. Counts below overlap. Single shifts change only one member, the sibling is the other extraction, and nominal alignments hold both original directional winners fixed.

| Visible flags | All | With both paths supported | Nominal pair passes | Both single shifts pass too | Sibling passes | Both nominal alignments pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](A/restart.json) ordinary | 334 | 187 | 334 | 90 | 332 | 60 |
| [A](A/restart.json) held | 182 | 80 | 182 | 17 | 182 | 81 |
| [B](B/restart.json) ordinary | 1,536 | 1,536 | 1,471 | 497 | 998 | 476 |
| [B](B/restart.json) held | 766 | 766 | 766 | 284 | 608 | 287 |
| [C](C/restart.json) ordinary | 19 | 12 | 19 | 19 | 19 | 18 |
| [C](C/restart.json) held | 9 | 9 | 9 | 9 | 9 | 9 |

| Worst visible witness | Direction and positions | Channel | Transform | Peak | Nominal / first alone / second alone | At nominal alignments | Other extraction |
|---|---|---|---:|---:|---|---:|---:|
| [A ordinary](A/witnesses.png) | 2@7 → 0@13 | 14/minimized | 205 | .789280 | .719084 / .710702 / .784187 | .777244 | .727614 |
| [A held](A/held-witnesses.png) | 2@7 → 0@13 | 14/minimized | 104 | .770032 | .722851 / .710716 / .763720 | .742889 | .722249 |
| [B ordinary](B/witnesses.png) | 3@11 → 1@8 | 24/minimized | 230 | .761193 | .724422 / .742341 / .741851 | .761193 | .751259 |
| [B held](B/held-witnesses.png) | 3@11 → 1@3 | 24/minimized | 72 | .762488 | .727732 / .750212 / .737209 | .762488 | .747360 |
| [C ordinary](C/witnesses.png) | 0@11 → 1@30 | 14/minimized | 981 | .749405 | .683037 / .723954 / .692766 | .662076 | .701693 |
| [C held](C/held-witnesses.png) | 0@28 → 1@24 | 18/minimized | 44 | .747556 | .684500 / .683055 / .699979 | .556627 | .670296 |

* **[A](A/first-loss.png)** has a bend, oval, projecting loop and fork. At 14 px on placements 13–15 the raw bend has two ends and no junction. Tiny kinks in the minimized path add two junction pixels. The projecting loop overlaps the bend in 251 ordinary and 178 held rows, [the fork](A/pair-0-3.png) in 83 and four. The bend shift alone crosses .74 at the worst witness. Another 187 ordinary collisions retain both paths.
* **[B](B/controls.png)** retains all endpoints and paths. The new fork carrying a loop again collides both with the [projecting loop](B/pair-1-3.png), 1,361 ordinary and 697 held rows including the axis, and with the [simpler fork](B/pair-2-3.png), 176 and 70. The first additional axis sampling clears and the second fails. The worst visible overlap persists in raw extraction and at the original alignments.
* **[C](C/first-loss.png)** loses bend incidence at 24 px in positions 2 and 22 and at 14 px in 17 and 18. Every score failure concerns the bend and projecting loop. The generating axis fails on both grids and both additional samplings. The first nine positions clear visually scored comparisons. All 19 ordinary and nine held visible failures require both shifts. At each worst visible witness the sibling and original alignments clear, and neither position of the bend is a lost view.
* **[P](P/GALLERY.md)** reproduces A after undoing the permutation, including every development program, local check, pixel, edge purchase and directional history. All six endpoint blocks on both grids have identical scores, indices, directions, flags and verdicts.
* **[H](H/first-loss.png)** reduces the wiggles to nearly straight lines in several minimized views. Rank 16, no flat columns, nonadditivity .074637 and maximum nominal forecast error .100968. All 39,210 rows fail on each grid. A has a lower score in every row. Ordinary winners change 38,254 times including 14,498 direction changes. This compares whole methods on one activation.

## Verification and cost

One free public GitHub-hosted Ubuntu 24.04 x64 job, image 20261129.29.1, Python 3.13.5. Verified direct request, single attempt and archive-only child, 261 files, 47,830,673 bytes and 260 checksums. Checked 788 Git pins, 640 experiment Python sources, 710 runtime digests, 28 locked packages, the three reference fonts and filter library. The worker's 72 recorded checkout names resolve to 62 pinned inputs on each arm, including [curve regions](https://github.com/Kommynct/orthography/blob/c308f9a6501518cc9b37303f0396b09d536dc9f5/phase114/curve_regions.py). All four denial controls and exact replay passed. Start, 44-file seal and held commitments match the logs at 09:01:50, 09:03:36 and 09:03:38 UTC. 323 regressions passed in 74.430 s. Experiment 459 s, job 627 s.

| Arm | Search / replay s | Child peak KiB | Primary / restart s | Cache hits | Ordinary / held field transformations |
| --- | ---: | ---: | ---: | ---: | ---: |
| [A](A/measurement.json) | 18.31 / 18.27 | 2,564,132 | 57.54 / 52.76 | 46 | 111,381,600 / 17,821,056 |
| [B](B/measurement.json) | 17.88 / 17.21 | 2,564,132 | 62.09 / 59.16 | 13 | 121,390,800 / 19,422,528 |
| [C](C/measurement.json) | 17.55 / 17.77 | 2,564,132 | 60.99 / 59.53 | 27 | 117,090,000 / 18,734,400 |
| [P](P/measurement.json) | 18.34 / 18.79 | 2,564,132 | 58.54 / 56.84 | 46 | 111,381,600 / 17,821,056 |
| [H](H/measurement.json) | 16.06 / 15.65 | 2,841,632 | 51.65 / 44.35 | 80 | 101,652,000 / 16,264,320 |

| Verification | Ordinary transform ties | Held transform ties | Near direction ties | Ordinary / held / axis errors |
| --- | ---: | ---: | ---: | ---: |
| [A](A/restart.json) | 5,272 / 12,199 | 0 / 0 | 0 / 0 | 9.44e-16 / 8.88e-16 / 2.28e-15 |
| [B](B/restart.json) | 6,217 / 13,058 | 0 / 0 | 0 / 0 | 2.11e-15 / 1.67e-15 / 2.22e-15 |
| [C](C/restart.json) | 6,985 / 16,610 | 0 / 0 | 0 / 0 | 1.78e-15 / 1.50e-15 / 1.44e-15 |
| [P](P/restart.json) | 5,272 / 12,199 | 0 / 0 | 0 / 0 | 9.44e-16 / 8.88e-16 / 2.28e-15 |
| [H](H/restart.json) | 9,544 / 17,576 | 0 / 0 | 2 / 0 | 1.11e-15 / 7.77e-16 / 5.55e-16 |

Search memory is the cumulative child high-water mark through replay. Each calculation used 796 point requests per arm. Transform ties are exact / within 1e−12, near direction ties ordinary / held. Error columns give rounded maxima across the independent dense, directional and selected-witness checks and the two additional axis samplings. Maximum disagreement below 2.28e−15, identical flags. Shared physical model, renderer and definitions limit independence.

35 projections per search. H used 36 and 1,050 comparisons. With replay and restart, 352 development and 1,320 endpoint projections, 5,016 masks per extraction. Verified 392,100 rows across 1,200 ordinary and 192 unseen settings, 784,200 directional maxima and as many selected witnesses, plus 28,800 additional directional axis values per submission per calculation. Reloaded original, staged and result records. [All five rollbacks](transactions.json) match the exact empty Git blob 80bb18ab5dbf66d7987313e9322cbdae7e006a8f.

## Next decision

Keep both topology and junction vetoes. Diagnose diagonal contact downstream on the archived masks. Test whether separate boundaries can keep physical clearance when the two cavities and the length between their attachments are allocated independently. Preserve every member's eligibility. At the same cost redirect crossings already excluded by a proven local veto to still possible joint choices, with exact accounting and a common comparison on every supported factorial choice. Keep all unmeasured states unresolved. No substitution, probability estimate, capacity bound, protected repair, human evidence or formal approval.
