# E8a · One start clears both grids and loses a path

[Protocol](https://github.com/Kommynct/orthography/blob/0a7b81dacff308c64f113548e3726b9eca730cad/experiments/canonical-skeleton/APERTURE_FRAME.md) · [Source](https://github.com/Kommynct/orthography/commit/0a7b81dacff308c64f113548e3726b9eca730cad) · [Request](https://github.com/Kommynct/orthography/commit/581ba2c9567a3e35cdc69e9ce7442d456c25a1e9) · [Run 52088481391](https://github.com/Kommynct/orthography/actions/runs/52088481391) · [Archive](https://github.com/Kommynct/orthography/commit/0bf9069c95c47496cb44da54ee2047ebb0e74b0f) · [Manifest](SHA256SUMS) · [Tests](tests.log) · [Runtime and inputs](provenance.txt)

[Empty](empty.json) · [Starts](starts.json) · [Seal](sealed.json) · [Held draw](transfer.json) · [Index](index.json) · [Search](summary.json) · [Turnover](changes.npz) · [Checks](verification.json) · [Transactions](transactions.json)

**Reject all five submissions. Stage 4 stays open.** B cleared all 39,210 rows on each grid and both extra axis samplings. Its bend gained junctions in two minimized views. C kept every path but failed 1,431 ordinary rows. A failed both requirements. No eligible nonempty predecessor. Retire every draw, challenge, program, selection and intermediate state.

## Which relationship survives?

[Full experiment](../../../APERTURE_FLOW.md) · [Earlier regression failure](../response-audit-20261227-32/REPORT.md) · [Earlier wall experiment](../response-audit-20261227-31/REPORT.md)

The [recount of E7a pixels](connectivity.json) confirms the predicted diagonal merger on **60 of 60** archived masks. Independent exterior flood fill and array labeling agree. All have two interior regions with edge adjacency, one including corners. The 211 raw and 124 minimized contacts below count pixel pairs between different interiors. The original test fills the exterior by edge adjacency, then labels interiors including corners. Both its veto and the separate junction veto stand. No retrospective credit.

| E7a trial | Raw two → one | Minimized two → one | Corner contacts, raw / minimized | Standalone incidence, raw / minimized |
|---|---:|---:|---:|---:|
| A17 | 6 / 6 | 6 / 6 | 40 / 23 | 1 / 1 |
| A18 | 6 / 6 | 6 / 6 | 68 / 32 | 0 / 0 |
| B16 | 6 / 6 | 6 / 6 | 26 / 18 | 3 / 3 |
| B18 | 6 / 6 | 6 / 6 | 41 / 29 | 1 / 1 |
| C19 | 6 / 6 | 6 / 6 | 36 / 22 | 1 / 1 |

![Archived wall masks with corner contacts](connectivity.png)

The new intervention gave the two openings separate movable boundaries. Compare the largest predicted ring occupancy before and after fitting with the measured clearance and surviving probes. Distances below use the construction frame. The 14 px column counts vacant unit neighborhoods at the two placements. The first failure uses the nominal position p0.

| Tag | Contact distance | Estimated hottest ring point, initial → relaxed | Exported clearance | 14 px filtered vacancy | First failed check | Complete / feasible |
|---|---:|---:|---:|---:|---|---:|
| [A17](A/search/GALLERY.md) | 1.858 | 0.332 → 0.315 | 1.823, 1.851 | 2, 2 | visible_topology_instability / p0 14 raw topology | 0 / 0 |
| [A19](A/search/GALLERY.md) | 1.861 | 0.328 → 0.313 | 1.872, 1.859 | 2, 2 | p0 14 raw link | 0 / 0 |
| [B18](B/search/GALLERY.md) | 1.851 | 0.322 → 0.318 | 1.813, 1.825 | 2, 2 | p0 14 raw incidence | 0 / 0 |
| [B19](B/search/GALLERY.md) | 1.858 | 0.343 → 0.315 | 1.847, 1.854 | 2, 2 | p0 14 raw link | 0 / 0 |
| [C16](C/search/GALLERY.md) | 1.859 | 0.335 → 0.313 | 1.856, 1.853 | 2, 2 | p0 14 raw link | 0 / 0 |
| [C18](C/search/GALLERY.md) | 1.851 | 0.323 → 0.318 | 1.815, 1.805 | 2, 2 | p0 14 raw incidence | 0 / 0 |

* All 72 cavity observations remained clear in exported ink, filtering, normalization and threshold. Three failed the vacancy test on the minimized skeleton. Of 72 new skeleton masks only four show the corner merger, all A17 at 14 px, one corner contact each. Independent recount agreed with the legacy count on all 840 development masks across A/B/C/P.
* The first path failure for every trial occurs already on the 14 px raw skeleton. In table order, standalone raw incidence passed 5, 4, 1, 6, 5 and 2 times out of six. Only six of the 36 raw views and six of the 36 minimized views matched the paths. These were A19, B19 and C16 at 24 px, both positions. Even when two junctions survive they can be much closer than intended. For example [A19](A/search/raw-controls.png) has nominal 14 px junctions at (11.676, 12.056) and (12.324, 12.056), .648 apart for a generated gap of 1.861. The standalone incidence check passes here and the path match fails.
* Reject the prediction that any of these separate openings would retain the required relationships throughout. The same shift from an early optical failure in [E6](../response-audit-20261227-29/REPORT.md) to a later failure does not establish a general impossibility. All six interventions on acyclic precursors passed the two local views.

## What did access buy?

The matched experiment includes the pivot and all 15 subsets of changes to it. When the pivot is locally clear and has distinct keys, a new tag with a local veto loses to it even under perfect remaining scores. For each start two tags were excluded from crossings on those grounds. Thus 4 of 16 groups have actual scores for all 150 terms, 12 have known disqualifications. The table compares access to separate openings with withholding them on exactly the same eligible comparisons and ranking. The wider comparison includes combinations with all prior tags.

| Start | Two-cycle tags | Matched without / with access | All without / with access | Unfinished with two cycles / could clear / could win | Excluded tags / units saved |
|---|---|---:|---:|---:|---:|
| [A](A/search/response.json) | 17, 19 | .782839 / .782839 | .779473 / .779473 | 225 / 0 / 0 | 17, 19 / 275 |
| [B](B/search/response.json) | 18, 19 | .846630 / .846630 | .723710 / .723710 | 225 / 0 / 0 | 18, 19 / 275 |
| [C](C/search/response.json) | 16, 18 | .974699 / .974699 | .752387 / .752387 | 225 / 0 / 0 | 16, 18 / 275 |

The result is unchanged everywhere. None of the 225 incomplete groups including one of these new tags on each start can pass or win. Missing scores remain unknown. There is no comparison to another fitted step. All three matched sets include a pair that fails even at its measured minimum. In the wider table every pair clears separately. Only B clears jointly.

| Start | Nominal / pivot / joint / extra cost | Total | Pivot → choice | Peak | Failures | Removed / new |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](A/search/response.json) | 350 / 234 / 175 / 531 | 1290 | 8, 5, 14, 7 → 16, 9, 14, 7 | .782839 → .779473 | 14 → 19 | 14 / 19 |
| [B](B/search/response.json) | 420 / 198 / 175 / 488 | 1281 | 8, 13, 6, 7 → 4, 17, 10, 15 | .846630 → .723710 | 25 → 0 | 25 / 0 |
| [C](C/search/response.json) | 315 / 252 / 175 / 538 | 1280 | 4, 13, 6, 11 → 8, 17, 6, 19 | .974699 → .752387 | 25 → 6 | 25 / 6 |

Independent A and B, C using A's basis with B's initialization, permutation P and matched historical H on A's exact activation. Tags are local to each start. Costs count one score under 1,200 transforms in both directions. First three waves, additional purchases to the pivot, eligible factorial and later purchases are separate. The first 256 combinations and 369 additions partition the 625. The factorial overlaps them. Every completed group has six generating comparisons and 144 visible comparisons. Support keeps nominal scores and requires both local observations. Loss columns compare common measured choices only.

| Start and alternatives | Groups | Nominal passes / measured | After support / screened | Fully clear / crossed | Local / crossing losses | Best crossed peak, all / supported | Unfinished / could clear / could win |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](A/crossings.npz) prior | 256 | 0 / 49 | 0 / 48 | 0 / 11 | 0 / 0 | .782839 / .782839 | 245 / 0 / 0 |
| [A](A/crossings.npz) matched | 16 | 0 / 4 | 0 / 4 | 0 / 4 | 0 / 0 | .782839 / .782839 | 12 / 0 / 0 |
| [A](A/crossings.npz) added | 369 | 0 / 36 | 0 / 36 | 0 / 25 | 0 / 0 | .779473 / .779473 | 344 / 0 / 0 |
| [A](A/crossings.npz) all | 625 | 0 / 85 | 0 / 84 | 0 / 36 | 0 / 0 | .779473 / .779473 | 589 / 0 / 0 |
| [B](B/crossings.npz) prior | 256 | 0 / 82 | 0 / 54 | 0 / 13 | 0 / 0 | .846630 / .846630 | 243 / 0 / 0 |
| [B](B/crossings.npz) matched | 16 | 0 / 4 | 0 / 4 | 0 / 4 | 0 / 0 | .846630 / .846630 | 12 / 0 / 0 |
| [B](B/crossings.npz) added | 369 | 3 / 30 | 3 / 30 | 2 / 23 | 0 / 1 | .723710 / .723710 | 346 / 0 / 0 |
| [B](B/crossings.npz) all | 625 | 3 / 112 | 3 / 84 | 2 / 36 | 0 / 1 | .723710 / .723710 | 589 / 0 / 0 |
| [C](C/crossings.npz) prior | 256 | 0 / 35 | 0 / 32 | 0 / 10 | 0 / 0 | .974699 / .974699 | 246 / 0 / 0 |
| [C](C/crossings.npz) matched | 16 | 0 / 4 | 0 / 4 | 0 / 4 | 0 / 0 | .974699 / .974699 | 12 / 0 / 0 |
| [C](C/crossings.npz) added | 369 | 0 / 40 | 0 / 40 | 0 / 28 | 0 / 0 | .752387 / .752387 | 341 / 0 / 0 |
| [C](C/crossings.npz) all | 625 | 0 / 75 | 0 / 72 | 0 / 38 | 0 / 0 | .752387 / .752387 | 587 / 0 / 0 |

| Measured minima | 0–1 | 0–2 | 0–3 | 1–2 | 1–3 | 2–3 | Joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](A/search/response.json) matched | .701126 (0) | .717600 (0) | .356488 (0) | .782839 (0) | .518609 (0) | .387835 (0) | .782839 |
| [A](A/search/response.json) all | .336100 (1) | .374879 (2) | .341045 (1) | .382804 (2) | .350967 (0) | .334659 (1) | .779473 |
| [B](B/search/response.json) matched | .682205 (0) | .375385 (0) | .644978 (0) | .408002 (0) | .846630 (0) | .639611 (0) | .846630 |
| [B](B/search/response.json) all | .337046 (4) | .334541 (0) | .353532 (0) | .364687 (3) | .657943 (3) | .358725 (1) | .723710 |
| [C](C/search/response.json) matched | .368623 (0) | .974699 (0) | .345981 (0) | .456438 (0) | .670533 (0) | .389497 (0) | .974699 |
| [C](C/search/response.json) all | .348398 (0) | .335428 (0) | .341750 (1) | .385622 (3) | .384561 (1) | .341988 (1) | .752387 |

Parentheses count incomplete pair choices still possible under local tests. Each minimum uses measured two-position scores with both endpoints supported. A pair may never extend to a complete group. No incomplete group can clear or outrank the submitted group under the frozen comparison. The [full record](summary.json) includes unfiltered minima, local survival, all subsets, missing data and bounds. Independent reconstruction found no bypassed better completed choice.

| Nominal pass | Tags | Peak | Displaced result | Known lower bound | Unmeasured pairs |
|---|---|---:|---|---:|---|
| B | 4, 17, 10, 15 | .723710 | passed | .723710 | none |
| B | 8, 17, 6, 15 | .723710 | passed | .723710 | none |
| B | 16, 9, 6, 7 | .733705 | lost crossing | .742514 | none |

* On [A](A/search/choices.png) the wider choice removes 14 flags and adds 19 elsewhere despite a lower peak. The branching loop at 0 overlaps both the fork and the bend. On [C](C/search/choices.png) the projecting loop and fork each conflict with the branching loop, repeating [E7a B](../response-audit-20261227-31/B/GALLERY.md). Pairwise options do not compose.
* On [B](B/search/choices.png) both passing groups require new tag 17 with **the same** earlier bend 15. The submitted group has the lower ordered key. The other receives no full audit or credit. B's third nominal pass fails after displacement. All three have complete comparisons.
* With the original 450-unit factorial, 261, 227 and 278 units respectively would remain after the pivot. The last additional edge needed by each submission was purchased at cumulative 186, 136 and 175. B's other passing group completed at 172. The extra allowance matters for resolving B's third nominal pass on the actual purchase order. Its last edge 6–9 cost 18 after 215, ending at 233. This evidence supports better coverage. It does not attribute the two clear scores to the saved work.

## What transferred?

| Submission | Axis | Ordinary peak / failures | Held peak / failures | Additional axis samplings | Lost views |
| --- | ---: | ---: | ---: | ---: | ---: |
| [A](A/GALLERY.md) · [search](A/search/GALLERY.md) | .741206 | .812822 / 4,829 | .801750 / 4,385 | .730389 / .732634 | 3 |
| [B](B/GALLERY.md) · [search](B/search/GALLERY.md) | .723710 | .723973 / 0 | .726798 / 0 | .718141 / .720407 | 2 |
| [C](C/GALLERY.md) · [search](C/search/GALLERY.md) | .745115 | .776489 / 1,431 | .778642 / 2,537 | .733166 / .735901 | 0 |
| [P](P/GALLERY.md) · [search](P/search/GALLERY.md) | .741206 | .812822 / 4,829 | .801750 / 4,385 | .730389 / .732634 | 3 |
| [H](H/GALLERY.md) · [search](H/search/GALLERY.md) | .969042 | .998944 / 39,210 | .998439 / 39,210 | .972670 / .973763 | 354 |

![A](A/controls.png)
![B](B/controls.png)
![C](C/controls.png)
![P](P/controls.png)
![H](H/controls.png)

[Physical and legacy checks](verification.json) passed separately on all five. No reported unresolved equivalence case or detected copy. Continuous registration remains a bounded search. All 149 PNG paths were reviewed, including 10 identical repeats of worst pair images, every combination plate, ink, axes, extractions, first losses and both grids of pair overlays. Visual review rejects all submissions in conjunction with the recorded vetoes. No image supplies a replacement.

| Visible failures | First five | First nine | Remaining | New held failures |
| --- | ---: | ---: | ---: | ---: |
| [A](A/A-guards.json) | 107 | 366 | 4,462 | 200 |
| [B](B/B-guards.json) | 0 | 0 | 0 | 0 |
| [C](C/C-guards.json) | 31 | 79 | 1,351 | 1,374 |
| [P](P/P-guards.json) | 107 | 366 | 4,462 | 200 |
| [H](H/H-guards.json) | 900 | 2,916 | 36,288 | 0 |

The first five and first nine are nested ordinary placement squares. Remaining failures lie outside the nine. New held failures are visible rows that passed on the ordinary grid. The following counts overlap. Single shifts change one member, the sibling uses the other extraction, and nominal alignments keep both original directional winners fixed.

| Visible flags | All | With both paths supported | Nominal pair passes | Both single shifts pass too | Sibling passes | Both nominal alignments pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [A](A/restart.json) ordinary | 4,828 | 4,755 | 396 | 47 | 1,268 | 2,022 |
| [A](A/restart.json) held | 4,385 | 4,352 | 902 | 24 | 1,451 | 1,817 |
| [B](B/restart.json) ordinary | 0 | 0 | 0 | 0 | 0 | 0 |
| [B](B/restart.json) held | 0 | 0 | 0 | 0 | 0 | 0 |
| [C](C/restart.json) ordinary | 1,430 | 1,430 | 895 | 162 | 678 | 660 |
| [C](C/restart.json) held | 2,536 | 2,536 | 1,265 | 166 | 504 | 89 |

| Worst visible witness | Direction and positions | Channel | Transform | Peak | Nominal / first alone / second alone | At nominal alignments | Other extraction |
|---|---|---|---:|---:|---|---:|---:|
| [A ordinary](A/witnesses.png) | 0@6 → 2@27 | 14/minimized | 217 | .812822 | .759766 / .769480 / .801329 | .804101 | .794896 |
| [A held](A/held-witnesses.png) | 0@6 → 2@27 | 14/minimized | 88 | .801750 | .765917 / .783861 / .786497 | .801750 | .789861 |
| [B ordinary](B/witnesses.png) | 1@4 → 3@20 | 14/minimized | 749 | .723973 | .692741 / .695224 / .717107 | .723973 | .708828 |
| [B held](B/held-witnesses.png) | 1@4 → 3@19 | 18/minimized | 184 | .726798 | .699862 / .717126 / .710360 | .726798 | .695405 |
| [C ordinary](C/witnesses.png) | 3@17 → 1@29 | 24/minimized | 978 | .776489 | .736062 / .766976 / .737496 | .741008 | .766941 |
| [C held](C/held-witnesses.png) | 3@17 → 1@29 | 24/minimized | 140 | .778642 | .749032 / .773244 / .752144 | .778642 | .773139 |

* **[A](A/first-loss.png)** gains a third tip and a junction on the bend at 18 px in placements 7 and 20, and two junction pixels at 14 px in 32. The raw bend passes. The worst ordinary collision already fails nominally, also fails on raw paths and persists with fixed alignments. The generating axis has a separate ordinary failure despite both extra samplings clearing. Repairing the bend's support alone could not suffice.
* **[B](B/first-loss.png)** has a clean raw arc in all 99 views of slot 3. After minimization placement 18 at 14 px has two tips but two junction pixels. Placement 28 at 24 px has three tips and a junction. The two highest visible scores use the same pair with other placements. A separation score alone cannot certify incidence. The other three members retained every path.
* **[C](C/GALLERY.md)** preserves all paths. See [fork against branching loop](C/pair-0-3.png) and [projecting loop against branching loop](C/pair-1-3.png). At its ordinary visible maximum the first shift alone crosses the threshold. Retaining nominal alignments also fails, though reoptimizing them increases the overlap. The held nominal already fails. The original generating sampling flags a pair on each grid while both extra samplings clear.
* **[P](P/first-loss.png)** repeats A, including the lost bend at remapped slot 0. Histories, choices, physical pixels, directional scores, winners, flags and verdicts agree after undoing the permutation. No independent replication credit.
* **[H](H/first-loss.png)** loses shallow turns and collapses several extractions to nearly coincident strokes. Rank 16 with no flat columns, nonadditivity .095177, maximum nominal forecast error .045418. All 39,210 rows fail per grid. H has higher scores than A throughout. Ordinary winners change 39,133 times including 21,163 direction changes. One comparison of whole methods.

## Verification and cost

One free public GitHub-hosted Ubuntu 24.04 x64 job, image 20261129.29.1, Python 3.13.5. Checked direct request, first attempt and archive-only child, 263 files, 48,804,995 bytes and 262 checksums. Verified 798 Git pins, 644 experiment Python sources, 716 runtime digests, 28 locked packages, three reference fonts and filter library. Per worker 73 checkout names resolve to 63 pinned inputs. Four denial controls and exact replay passed. Start, 44-file seal and held commitments match the logs at 09:33:26, 09:34:54 and 09:34:55 UTC. 329 regressions passed in 58.068 s. Experiment 375 s, job 516 s.

| Arm | Search / replay s | Child peak KiB | Primary / restart s | Cache hits | Ordinary / held field transformations |
| --- | ---: | ---: | ---: | ---: | ---: |
| [A](A/measurement.json) | 14.31 / 14.28 | 2,195,868 | 49.29 / 46.32 | 30 | 116,239,200 / 18,598,272 |
| [B](B/measurement.json) | 14.34 / 14.36 | 2,197,092 | 46.90 / 44.86 | 46 | 111,343,200 / 17,814,912 |
| [C](C/measurement.json) | 14.22 / 14.05 | 2,197,092 | 48.72 / 46.07 | 35 | 114,680,400 / 18,348,864 |
| [P](P/measurement.json) | 14.40 / 14.42 | 2,197,092 | 48.90 / 46.06 | 30 | 116,239,200 / 18,598,272 |
| [H](H/measurement.json) | 13.59 / 13.47 | 2,843,100 | 39.61 / 37.51 | 73 | 103,669,200 / 16,587,072 |

| Verification | Ordinary transform ties | Held transform ties | Near direction ties | Ordinary / held / axis errors |
| --- | ---: | ---: | ---: | ---: |
| [A](A/restart.json) | 4,382 / 12,287 | 0 / 0 | 0 / 0 | 8.88e-16 / 9.99e-16 / 2.78e-15 |
| [B](B/restart.json) | 4,852 / 13,051 | 0 / 0 | 0 / 0 | 8.88e-16 / 8.88e-16 / 1.05e-15 |
| [C](C/restart.json) | 5,524 / 12,168 | 0 / 0 | 0 / 0 | 1.78e-15 / 1.55e-15 / 2.00e-15 |
| [P](P/restart.json) | 4,382 / 12,287 | 0 / 0 | 0 / 0 | 8.88e-16 / 9.99e-16 / 2.78e-15 |
| [H](H/restart.json) | 16,244 / 27,306 | 3,267 / 3,267 | 0 / 0 | 7.77e-16 / 7.77e-16 / 1.11e-15 |

Search memory is the cumulative child high-water mark through replay. Each calculation used 796 point requests per arm per grid. Transform ties are exact / within 1e−12, near direction ties ordinary / held. Errors are rounded maxima across independent dense, directional and selected-witness checks and additional axis samplings. Discrepancies below 2.78e−15, identical flags. Physical model, renderer and definitions are shared.

35 projections per search. H used 36 and 1,050 comparisons. Including replay and restart, 352 development and 1,320 endpoint projections, 5,016 masks per extraction. Verified 392,100 rows across 1,200 ordinary and 192 unseen transforms, 784,200 directional maxima and as many selected witnesses plus 28,800 additional directional axis values per submission per calculation. Reloaded original, staged and result bytes. [All five rejections](transactions.json) restored the exact empty Git blob 80bb18ab5dbf66d7987313e9322cbdae7e006a8f.

## Next decision

Stop spending both cyclic alternatives on a short bridge. Test whether reallocating an existing path's turn and length can supply an alternative that survives minimization and separates jointly. Trace the junctions from the actual raw path into the fitted raster, including passing controls. Preserve the original pipeline and all vetoes. Distinguish a physical failure, an unavoidable rival, incompatible choices, incomplete information, selection and transfer on fresh starts. No inference about success probability, larger sizes, human reading, formal approval or repair of a nonempty state.
