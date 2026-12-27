# R3. A blind repair that moves a clear member

[Protocol](https://github.com/Kommynct/orthography/blob/06457c44cea18f93ddc2e171682f79966de3122b/experiments/canonical-skeleton/BLOCK_RECOVERY.md) · [Specification](https://github.com/Kommynct/orthography/blob/06457c44cea18f93ddc2e171682f79966de3122b/experiments/canonical-skeleton/opportunity_spec.json) · [Source](https://github.com/Kommynct/orthography/commit/06457c44cea18f93ddc2e171682f79966de3122b) · [Request](https://github.com/Kommynct/orthography/commit/ea65e5661c6e426c768fccbb6c4d11a7c46c303a) · [Run 52060509254](https://github.com/Kommynct/orthography/actions/runs/52060509254) · [Archive](https://github.com/Kommynct/orthography/commit/de934ce81d40dacda1c27716d805bb915a08e427) · [Manifest](SHA256SUMS)

**Accept one blind joint recovery.** Of eight options, the solver chose both changes before the audit. Its first edit alone repairs every failed comparison but breaks every comparison between the two edited members. The other edit alone breaks that same set. Only the simultaneous change qualifies. This transfers [R2](../response-audit-20261227-18/REPORT.md) to a new task. Repeat the **same joint method** on a disjoint signed opportunity before advancing.

![Withheld factorial in order 00, 10, 01, 11](reference/controls.png)

![Sealed edits, both rejections and the qualifying joint result](trials/controls.png)

[Withheld groups and overlays](reference/GALLERY.md) · [First probes](screen/first/GALLERY.md) · [Second probes including a veto](screen/second/GALLERY.md) · [Trial exports, axes, extractions, placements and overlays](trials/GALLERY.md)

## Matched components

| State | Axis peak | Through nine offsets | Full peak | Failed rows |
|---|---:|---:|---:|---:|
| Both starts | .794380 | .841013 | .843338 | 6,535 |
| Reference 10 | .903893 | .950917 | .961573 | 6,535 |
| Reference 01 | .794380 | .864948 | .894690 | 13,070 |
| Reference 11 | .637646 | .720104 | .724407 | 0 |
| Trial 10 | .898897 | .940163 | .952447 | 6,535 |
| Trial 01 | .794380 | .864948 | .871696 | 13,070 |
| Trial 11 | .655022 | .701485 | .712296 | 0 |

[Reference decisions](reference/control.json) · [Trial decisions](trials/control.json) · [Independent verification](verification.json)

In archive order the initial failures comprise all 6,535 rows of 0–2. Member 1 passed all 19,605 of its rows. In each factorial, both first steps broke all 6,535 on 0–1. All shared patterns were 0110 in 00, 10, 01, 11 order. The largest absolute mixed differences were .707559 reference and .692596 trial. Both first steps restored the initial bytes. From isolated copies of 10 and 01, the two second steps repaired 6,535 and 13,070 respectively and both replaced the checkpoint. Neither sequential order could reach its second step under protection.

Both direct changes cleared 1 axis, 486 original and 6,048 additional failures with zero new failures. They protected all 26,140 incident passes and left 6,535 fixed rows unchanged. Overall excess fell by .103338142325204 on both calculations. Family excess fell to zero. All ten moves had zero fixed drift. The six qualified replacements and four exact rollbacks match their recorded hashes. Each trial retained all poles, radii and required support, with 198 matched extractions per member per group. Exported areas rose from 24.826 to 66.556 and 60.860 to 66.739 on the selected changes. Direction, switched sites and topology survived both envelopes, finer and final export. No physical, legacy, equivalence or unresolved veto in any of the eight groups. All six bidirectional region registrations per group ran. The smallest reported residual was .186849. The supported axis and region invariants also separate every pair. This does not settle general curved equivalence.

[Row 1045](trials/lost-10.png) shows the conflict at 14 px raw, placements 31 and 21. The sequence is .444583, .952447, .871696 and .710506 with four different winning transforms. The [initial peak](trials/pair-0-2.png) was minimized 14 px, 2→0, placements 20 and 5, transform 984. The [new peak](trials/pair-0-1.png) was raw 14 px, 0→1, placements 31 and 28, transform 972. On direct replacement, 32,673 trial winners changed, 19,725 changing direction. [Trial ties](trials/turnover.json) include 47,081 exact directional ties, 66,576 within 1e−12 and two near ties between directions. [Reference](reference/turnover.json) counts were 45,230, 68,984 and six, with 32,675 winner changes and 24,571 direction changes.

## Why the solver moved both

The [anonymous start](inputs.json) put these members at 3 and 2. The neutral intervention projected .978068 against the previously clear one. Among the four joint options the [screen](block-answer.json) selected option 6, first probe 30 with second probe 0, at .698820. The two numerical incumbents together screened at .738061. Only the sealed selection receives credit. The full outcome for the incumbent pair is unknown. Finite ranks were 8/8 and 3/3 with no flat columns. The second site's neutral displacement stayed ahead of both signs on all three coordinates. Its alternative, probe 4, lost an opening at 14 px and was vetoed. The alternative at the first site displaced its numerical leader.

[Post-seal forecasts](prediction.json) on 19,605, 19,605 and 32,675 affected rows peaked at .913426, .773287 and .664052 in 10, 01 and 11. No false alarms or misses, but absolute errors reached .052217, .100484 and .057275. Directional choice disagreements occurred on 15,048, 19,348 and 28,493 rows. Threshold agreement here is weak evidence for ranking accuracy.

## Integrity and cost

[267 tests](tests.log) passed in 76.382 s. [Provenance](provenance.txt), logs and [172 entries](SHA256SUMS) agree with the direct request, tree, attempt 1, public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, Python 3.13.5, locked wheels and verified fonts. The [reference commitment](commitment.json) and answer hashes match the sequential log seals. The [replay](block-replay.json) matched both method and input receipts, filter checks, rankings and projections. The [initial block](starting-parity.json) matched byte for byte in scores, indices, directions and ties. The replay shares the renderer and physical checks. Independent dense and selected remeasurement verify the reductions. No universal isolation or independent human audit is implied.

[496 s](elapsed-seconds.txt) excluding tests. Generation and selection took 9.969 s, replay 9.936 s. The 49 and 7 site probes plus screens used 3,108,000 directed scores per pass. [Forecast](prediction-cost.json) cost 24.098 s and 3,376,800 scores. Including screens and restarts, 1,576 renders after 560 exact primary reuses, 4,728 masks of each kind. [Reference](reference/summary.json) and [trial](trials/summary.json) primary times were 119.044 and 114.653 s. [Restarts](reference/restart.json) took 89.964 and [91.321 s](trials/restart.json), with peak reported memory 599,432 KiB. Each scorer used 235,659,600 and 237,390,000 directed transform scores with 2,093 and 2,089 exact point hits in 3,184 requests per table. On 313,680 rows, 627,360 directional maxima and as many selected scores agreed within 1.78e−15, with identical flags.

I inspected the eight groups, four probes, all distinct 33-offset panels, axes, raw and minimized views, pair and fixed-row overlays. The starting panels and pixel archives match exactly. The submitted loop remains closed and the two connected openings remain separate, including at 14 px. The stem and three branches survive. Small irregularities in thinning at the initial line ends do not define a distinction. No further visual rejection.

**Limit.** Only two members admit this operator. One has a unique failing partner outside that domain. One can argue the starting graph already implies the two edit types. The consequential choice was whether to use both. The ablation tests identical components from one search. It cannot exclude an independently optimized single repair or other order with different edits. The method also depends on fixed end conditions and limited topology access. Retire every outcome. Require replication under matched work, including signed material, verified local flatness and held transforms. No population rate, empty construction, reading or formal claim.
