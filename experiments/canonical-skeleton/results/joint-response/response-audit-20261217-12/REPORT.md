# B2 and full diagnostic, measurement succeeded, alphabet rejected

[Run 50188687497](https://github.com/Kommynct/orthography/actions/runs/50188687497) · [Protocol](../../../RECOVERY_AND_ALPHABET.md) · [Manifest](SHA256SUMS) · [Controls](GALLERY.md) · [Alphabet](alphabet/GALLERY.md)

Request b856d3f9 on 0b1812e6, archive 66d2e286 one commit later. First attempt, GitHub-hosted Ubuntu 24 x64, [Python 3.13.5 and locked runtime](provenance.txt). The 256 manifest paths cover all original payloads. [125 shared tests](tests.log), [7 trace tests](trace-tests.log) and [7 alphabet tests](alphabet/tests.log) passed. Numerical coverage held. No formal admission.

## All 36 identities reduced to a single open path each

![Generated 36 slots](alphabet/chart.png)

![Generating cubic axes](alphabet/generated-axes.png)

[Birth and projection](alphabet/birth.json) · [Graphs](alphabet/graphs.json) · [Nominal audit](alphabet/audit.json) · [Independent offsets](alphabet/summary.json) · [Exact witnesses](alphabet/copies.json)

All 36 connected graphs have two terminals, maximum degree at most two and one fewer edge than nodes. Every filled region has one component and no holes. The program already lacks structural diversity before extraction. Of 1,004 latent intervals the projection activated 101, represented by 115 cubic edges. A large interval count alone does not establish access to junctions or loops. Both relaxed steps improved the worst proxy (.992215 → .985681 → .978244). The final projection minimizes per-slot length-weighted distance to fractional gates at fixed priority for physical flags. It carries no joint skeleton score. A positive coefficient for a gate below .5 penalizes selecting its interval. This is a hypothesis for the collapse, not yet a causal finding. 24 of 36 solver records have positive objective gaps. No hard witness fallback. X and 3 used restoration flags. Slot 3 has only 1.808 units of axis length. Eight coherent geometry failures affect M, X, 1 and 3. All 25 legacy failures remain binding.

| Channel | Nominal failing pairs | Any offset | Failing rows | Worst pair | Peak |
|---|---:|---:|---:|---|---:|
| axis | 572 | 572 | 572 | A / 4 | 0.990144 |
| 14/raw | 591 | 598 | 48150 | M / 8 | 0.999602 |
| 14/minimized | 599 | 606 | 48400 | Q / 6 | 0.999878 |
| 18/raw | 595 | 603 | 48294 | M / 8 | 0.999126 |
| 18/minimized | 595 | 607 | 48638 | 4 / 5 | 1.000000 |
| 24/raw | 595 | 600 | 48150 | W / Z | 0.999123 |
| 24/minimized | 594 | 600 | 47992 | 5 / 6 | 0.999853 |

601/630 pairs fail at zero offset. Independent offsets add eight distinct pairs, giving 609/630 (96.7%) and 290,196/306,810 failing rows. Only 21 pairs clear the score ceiling. Axis alone flags 572. The problem predates placement. No masks were degenerate. Bounded bidirectional region checks flagged zero of 630. Exact piecewise-linear mask comparisons found D/6 at 14 px (offsets 0,3), 4/5 at 18 px (5,6, half-turn) and 5/6 at 24 px (7,3), all minimized. These are equivalences of extracted graphs. They do not certify matching continuous ink or human confusion. The named labels index slots only. None may seed synthesis.

Nominal parity was exact. Full and recorded-winner float64 checks across 1,200 transforms differed by at most 9.35e−7 with identical flags. 324 offset renders, 972 extractions per kind, 30 point cache hits, 734,265,600 directed evaluations per scoring pass, 52.23 s verification, 213.29 s overall, peak 488,664 KiB. Both scorers share masks. The visual styles are specimens, not independently qualified styles.

## Recovery of the divided counter

[Trace](division.json) · [All nine offsets](division.png) · [Masks](division.npz)

Support bounds, finer sweep and export agree on the added divider. At 14 px the thresholded filtered image already has no holes in all nine views. Raw sample counts in offset order are 4, 2, 2, 1, 1, 1, 1, 2, 2. Offsets 3, 4, 5 and 6 are unscorable. At 18 and 24 px both holes reach threshold in all views. The current counter reports one hole after thinning at 18 px offsets 7 and 8, and at 24 px offsets 2, 7 and 8. Check the counting rule before assigning these five events to thinning. It fills holes using four-connected exterior traversal and groups hole pixels using eight-connected labeling. Diagonal contact can merge distinct cavities in that count. Correct extracted incidence was measured in only 9/27 comparisons per skeleton type. No division score. C column 2 repeats the source.

## Fifteen scored interventions

[Design](design.json) · [Summary](summary.json) · [Individual guards](isolated-guards.json) · [Matched scores](matched.json) · [Matched witnesses](matched.png) · [Rival witnesses](witnesses.png)

Every intended support probe agreed at the tested envelope endpoints and exported path. Endpoint topology agreement alone is not a proof for every intermediate shape. First miss counts track the intended relationship across 27 observations. Incidence requires the recorded terminal and junction criteria at both ends. That test does not verify full graph correspondence. Width uses mass through threshold. Matched failures compare an edit to its own reference in 487 rows. The last columns compare isolated substitutions against the other three identities in 2,922 rows. Y requires all applicable guards for the group. A row crossing is distinct from a changed score.

| Edit | First miss or retained | Incidence raw / min | Matched failures | Matched peak | Guards | New / repaired | Rival peak |
|---|---|---:|---:|---:|---|---:|---:|
| bow | retained 27 | 27 / 27 | 487 | 0.91145 | Y → Y | 0 / 457 | 0.76798 |
| taper | retained 27 | 27 / 27 | 487 | 1.00000 | Y → Y | 4 / 0 | 0.84451 |
| attached | retained 27 | 27 / 27 | 397 | 0.80490 | Y → N | 115 / 0 | 0.99950 |
| overlaid | retained 27 | 27 / 27 | 397 | 0.80490 | Y → N | 115 / 0 | 0.99950 |
| extend | minimized 1, retained 26 | 27 / 26 | 487 | 0.98818 | Y → Y | 267 / 1 | 0.81880 |
| remove | retained 27 | 27 / 27 | 457 | 0.84246 | Y → N | 30 / 15 | 1.00000 |
| relocate | retained 27 | 27 / 15 | 245 | 0.83116 | Y → Y | 83 / 22 | 0.84739 |
| reconnect | filtered 18, retained 9 | 0 / 10 | 388 | 0.93598 | Y → Y | 55 / 90 | 0.85546 |
| open | retained 27 | 27 / 22 | 1 | 1.00000 | Y → Y | 0 / 0 | 0.84286 |
| close | retained 27 | 27 / 22 | 1 | 1.00000 | Y → Y | 0 / 0 | 0.84286 |
| delete_arc | retained 27 | 27 / 26 | 0 | 0.48902 | Y → Y | 482 / 0 | 0.86995 |
| spacing | retained 27 | 27 / 27 | 487 | 0.99959 | N → N | 161 / 0 | 0.84286 |
| nonaffine | filtered 12, retained 12, normalized 3 | 27 / 27 | 487 | 0.97800 | N → N | 0 / 0 | 0.84286 |
| bridge | retained 27 | 27 / 27 | 479 | 1.00000 | N → Y | 15 / 0 | 0.84286 |
| sever | retained 27 | 21 / 21 | 1 | 1.00000 | N → N | 643 / 0 | 0.96703 |

Only the [bow](bow-trace.json) gives guarded protected descent. The peak drops .842864 → .767980, 472 → 15 failures, zero new. All 487 matched comparisons still exceed .74. Conversely, deleting the arc clears every matched comparison and creates 482 rival failures. The fully changed A arm creates 123 new failures and fails guards. No joint arm clears the ceiling. The bow is an exposed positive control requiring independent placement checks.

Relocation retains the landmark in all 27 views but only 15 minimized incidence checks succeed. Reconnection loses the landmark first at filtering in 18 views and has zero correct paired raw incidence checks. Opening, closing and severing clear the visible comparisons while the unchanged generating axis alone flags each matched pair. Signed ink and generating paths encode different information. Retain both tests. Disconnected reference geometry already violates legacy connectedness and erosion requirements for the component edits.

[Branch twins](junction-comparison.json) have identical exported support, sampled axes, pixels, masks and rival rows. The attached branch passes local checks. The overlay fails redundant overlap. [C](C-guards.json) reports two five-unit horizontal paths with full exposure, [D](D-guards.json) reports one ten-unit path with zero of three exposed samples. The shared-node exemption and sample locations depend on incidence. Both substitutions also encounter extracted copies against a rival. Do not infer a physical distinction from the exposure decision.

## Nuisances and decision

Across four isolated substitutions per nuisance, new/repaired incidences are split 0/0, shift 59/62, transpose 56/57, micro 0/0 and decoration 46/12. Maximum absolute score changes round to .0435, .1120, .1385, .0000 and .0691 respectively. Repeated rows across substitutions are counted separately. Whole-group shift creates 40 and repairs 42 while increasing the peak to .871008. No isolated nuisance earns protected peak descent. Protection alone is insufficient without guards.

The 97,848 overlapping entries agree exactly. All 315,576 nine-offset maxima and saved witnesses passed float64 checks within 9.80e−7 without flag changes. The nine-offset pass used 414,520,800 directed evaluations and 734 cache hits. B2 took 212.44 s, including 41.72 s verification, peak 538,820 KiB. The separate division replay adds 18 renders and 54 masks per kind to the 560 and 1,680 panel counts.

Next isolate pre-render loss in the frozen full-size projection and check cavity counting directly on the stored masks. Keep the bow available for later placement-controlled tests. No new inventory, solver family, descriptor, gate change or claim of reading benefit.
