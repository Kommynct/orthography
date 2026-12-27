# E20 · Savings survived a fresh run. The same decisions still fail.

[Protocol](https://github.com/Kommynct/orthography/blob/c3e7d6a19aeabd344b307fcac1e00699d233504e/experiments/canonical-skeleton/LIVE_PURCHASES.md) · [Source](https://github.com/Kommynct/orthography/commit/c3e7d6a19aeabd344b307fcac1e00699d233504e) · [Request](https://github.com/Kommynct/orthography/commit/a48bca75aa4f5ce12dbc8af63e1eb3f8913da165) · [Run 52124148037](https://github.com/Kommynct/orthography/actions/runs/52124148037) · [Archive](https://github.com/Kommynct/orthography/commit/550e7530ad3aaaca6124f8cba252b9d237a06362)

**Keep Stage 4 open.** The first prediction held on B. The second failed on all three starts. Keep verified omissions and the two spending limits. Stop refining the order for now. Investigate how the actual shape of an open turn affects both its fitted path and its closest rivals. The previous release of new junction structures now offers an escape from a compulsory bend on A. Whether any escape survives full measurement is unknown.

| Start | Submitted programs | Development | Ordinary peak / flags | Unseen peak / flags | Physical losses |
|---|---|---:|---:|---:|---:|
| A | 4 9 14 19 | .705300 | .733755 / 0 | .721127 / 0 | 2 |
| B | 8 5 6 15 | .717994 | .748116 / 13 | .758976 / 37 | 0 |
| C | 16 5 10 7 | .731420 | .767821 / 35 | .756433 / 7 | 3 |
| P | 12 5 18 11 | .705300 | .733755 / 0 | .721127 / 0 | 2 |
| H | historical | — | 1.000000 / 39,210 | .997391 / 39,210 | 220 |

## Two different meanings of saving work

[Payments and coverage](summary.json) · [Joint dependence and controls](dependence.json) · [Independent decisions](verification.json)

No locally blocked purchases. Each block originally cost 450. Across every omitted crossing all 25 possible uses had both a veto and no optimistic improvement over the complete matched leader. The independent reader checked both limits, the queue and every use including incomplete groups. Each omission leaves four immediate failed groups less fully measured. The proof protects the choice and the passes. It cannot recover the missing failed scores.

| Start | Initial → before block | Paid block | Later | At first limit | Final / 1,295 | Complete at both limits | Passes at both |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 546 → 690 | 450 | 150 | 1,290 / 1,295 | 1,290 | 21 | 15 |
| B | 483 → 663 | 432 | 199 | 1,276 / 1,277 | 1,294 | 15 | 15 |
| C | 483 → 663 | 432 | 77 | 1,172 / 1,277 | 1,172 | 12 | 2 |

A had five units left and needed at least eighteen. B skipped 15–18 at .750683 nominal. The extra eighteen plus the remaining unit let it buy 6–13 for 4,13,6,15, shared six ways. It passed at .692239 but the smallest remaining bill fell only from 54 to 36. One unit remained. C skipped 12–18 at .766654 nominal. All still possible groups needed missing placements and the eligible queue was empty with 123 units left. No additional group even became individually affordable with observed placements. No choice changed. Other purchasing orders halt at their first unknown, including inside the block on B and C. A also reaches an unknown at 4–18.

## What can actually vary

On identical purchased data, with unchanged rank, withhold the direct expansion, then also its material descendant. Minimum removals count the fewest distinct programs whose loss would kill every measured supported pass. They measure dependence within these tables only.

| Start | Without direct | Without both | All | Unordered inventories | Min removals | Necessarily fail | Unresolved complete | Min removals left |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 5 | 1 | 15 | 3 | 2 | 3 | 12 | 2 |
| B | 15 | 9 | 15 | 2 | 2 | 5 | 10 | 1 |
| C | 2 | 2 | 2 | 1 | 1 | 2 | 0 | 0 |

Of 32 development passes, ten share a demonstrated fatal member or pair. The 22 others received no full audit. A's twelve remaining alternatives use a ring, fork, projecting loop and four-tip two-junction expansion. They have no single compulsory program, yet share the same structural comparison between related branches and cluster near the ceiling (.733685–.738680). B's ten require 19. C's two share a lost path and both failed pairs. Neither the variation nor the counts estimate a success probability.

Disjoint first exclusions in each 625-group table were 225/310/10 on A, 305/285/0 on B and 305/310/2 on C for member or copy, nominal and displaced vetoes respectively. A further 65/20/6 groups remain incomplete, including 38/10/0 with placements available. None can finish from the remaining budget. All missing measurements stay unknown. This is a different situation from [E12](../response-audit-20261227-38/REPORT.md), where known vetoes removed every group on both independent starts.

## First failures and visual review

All three entrants passed similarity at the first nine ordinary placements. Inspection covered all 149 PNG entries (139 distinct), including development rejections, actual outlines, axes, 33-position raw and fitted panels, overlays and failure witnesses. The same broad set of forms reappears in the submissions despite the structural alternatives in development. Each of A, B and C includes a closed contour, projecting loop, fork and open curve. See [all new turn effects](turns.png) and [transfer](transfer.json).

### A · [Submitted views](A/GALLERY.md) · [Search](A/search/GALLERY.md) · [Turns](A/turns.json)

![A controls](A/controls.png)

Both grids cleared. At 18 px placements 16 and 32 the raw bend has two ends and no junctions. A single accepted quadratic produces a one-pixel spur, false junction and third tip at each placement. The spur is visible near the middle of the curve. No joining of primitives or loss during pruning is needed. No stability warning on any submitted program or pair. Program 14 kills three groups.

### B · [Submitted views](B/GALLERY.md) · [Search](B/search/GALLERY.md) · [Restart](B/restart.json)

![B controls](B/controls.png)

All physical paths survived. Ordinary failures divide 12 projecting loop against bend and one fork against bend. Unseen failures divide 26 and eleven. They occur on minimized paths, predominantly at 14 px, with one at 18 px. Raw comparisons pass. Both ordinary pair maxima require changing the alignment relative to nominal. Both unseen pair maxima can fail under the fixed alignment. At the worst fork–bend crossing each one-sided shift passes (.700285 and .695635). The warning caught the projection comparison and missed the fork. The E14 alternative 8,5,18,19 is unresolved.

### C · [Submitted views](C/GALLERY.md) · [Search](C/search/GALLERY.md) · [Turns](C/turns.json)

![C controls](C/controls.png)

The bend lost incidence after fitting at 24 px placement 7 and 14 px placements 16 and 23. The first two show a false spur, the third a square. All three arise inside one quadratic. The bend had no physical warning. Six ordinary and one unseen failure involve the fork and bend at 18 px minimized. The remaining 29 and six involve fork and projection at 14 px, including raw failures. At the ordinary worst minimized fork–projection row the nominal transform gives .680584 and the raw sibling reaches .744134. The unseen worst gives .679267 at fixed alignment. The fork–bend ordinary maximum needs an alignment change, the unseen maximum can fail without one. Warnings caught fork–projection, missed fork–bend and also marked a passing pair.

### P · [Submitted views](P/GALLERY.md) · [Search](P/search/GALLERY.md)

![P controls](P/controls.png)

A under [2,0,3,1], including its two spurs. Exact relabeled history, requests, charges, selection, pixels, both directions and flags. Zero score discrepancy under relabeling.

### H · [Submitted views](H/GALLERY.md) · [Search](H/search/GALLERY.md)

![H controls](H/controls.png)

Fresh matched historical evaluation. Nearly coincident waves, lost turns, one guard violation and failure of every row on both grids.

## How far to eight?

[Earlier progress and difficulty](../response-audit-20261227-45/REPORT.md#progress-toward-eight-and-difficulty) · [Third isolated C](../response-audit-20261227-44/REPORT.md) · [Previous spending evidence](../response-audit-20261227-46/REPORT.md)

The strongest advance since the first verified four is now a measured way to escape a shared failed member. Releasing additional junctions and controlling real filled area made structurally different groups compatible. Both independent starts here need two program removals to kill all development passes. A retains this property after propagating its actual rejection. This gain precedes the new savings. The matched payments cannot explain it.

The hard part is selecting a group that survives the **intersection** of two independent tests. A would still lose on its two fitted pixels even with perfect pair separation. B would still lose with perfect path retention. C shows both at once, including a collision away from the bend. A larger nominal margin, a blanket third position or deleting all curved options lacks supporting evidence. The [previous test of a third shift](../response-audit-20261227-43/REPORT.md) also showed the opportunity cost.

First isolate the effect of within-path curvature on fitted incidence, with unmodified raw and minimized observation. Retain the parent and measure the transfer to every available rival. Separately track whether different branches still collapse onto the same registered geometry. Keep a route for changing clear members. If a new motion loses the original feature or shifts failure to rivals, do not promote it on local evidence. A cost saving by itself is no longer a sufficient reason for a new run.

Replication remains high difficulty. Only E11, E12 and E17 have a verified C apiece. Require A and B independently, crossed C and exact permutation P in one frozen procedure, plus fresh H, with full visual and numerical acceptance. No substitution or pooling. Then eight has 28 unordered pairs against six here, before multiplying by placements, directions and grids. The finite 625-group control cannot be the scaling method. Retain it as an oracle for bounded propagation, exact exclusions and unknowns. No estimate of runs to success, capacity at 36, human superiority or width follows.

## Verification

[Tests](tests.log) · [Inputs and runtime](provenance.txt) · [Timing](progress.jsonl) · [Draws](starts.json) · [Seals](sealed.json) · [Transactions](transactions.json) · [Archive sums](SHA256SUMS)

Reviewed direct source, request and archive children. Job 161175656892, attempt one, public GitHub-hosted Linux X64 Ubuntu 24.04 image 20261129.29.1, contents write only, pinned actions, CPython 3.13.5, locked environment, healthy reference fonts and 891 input checks including previous manifests. All 399 tests in 83 modules passed in 68.775 s before draws. Four 16-byte commitments, independent A and B, crossed C, P and matched H, replay equality, isolation restrictions and 44 seals before 96 independent challenge bytes. 267 s experiment, each search under 12.43 s, child peak 2,831,216 KiB. Two single-thread lanes. Poll arms used 35 projections each, H 36 and 1,050 units. Including replay and restart 352 development and 1,320 endpoint projections, 5,016 masks per extraction. Archive-only addition of 272 files plus manifest.

Exported 112 px ink, generating axes, raw and minimized paths at 14/18/24 px, 33×33 independent placements, both directions, 1,200 ordinary and 192 unseen transforms. Identical restart pixels and flags, all 392,100 rows, 784,200 directional maxima and their winners plus both extra axis samplings within 3.89e−15 in float64. Checked canonical response digests, staged candidate bytes and exact empty rollback on every rejection. No protected inputs or formal changes.
