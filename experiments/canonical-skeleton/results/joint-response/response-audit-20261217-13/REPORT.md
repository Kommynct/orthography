# Every latent graph had branches and cycles

[Run 50193768887](https://github.com/Kommynct/orthography/actions/runs/50193768887) · [Protocol](../../../PROJECTION_ACCESS.md) · [Summary](summary.json) · [Records](access.json) · [Original chart](../response-audit-20261217-12/alphabet/GALLERY.md)

All 36 original selections replayed as open paths. All 36 full incidence graphs contained vertices with degree at least three and cycles. The loss occurred by binary projection. It cannot be attributed solely to a lack of incidence in these input graphs or subsequent rendering. This check concerns graph incidence. Parallel intervals can form a cycle without enclosing a visible hole.

## Where access failed

For each slot and each feature independently, keep the original minimum restoration flag and sampled model. Compare the conditional solver's lower bound with the archived open path's cost, allowing 1e-5. A strict lower bound above a known path cost is evidence against that feature even when the archived path itself is suboptimal.

| Feature | Higher cost bound | Reported infeasible | Gap unresolved | Cheaper or tied witness |
|---|---:|---:|---:|---:|
| Branch | 27 | 8 | 1 | 0 |
| Cycle | 14 | 21 | 1 | 0 |

All 29 infeasibility reports occur in the 34 unflagged slots. A, Z, 0, 1, 2, 5, 6 and 7 exclude both features under this model. Flagged X contributes to both higher-cost counts. Both unresolved comparisons are flagged 3. Excluding both flagged slots gives 26 branch and 13 cycle cost barriers. There were 43 returned supports across the two queries, with identical masks between queries at B, D, P, 8 and 9. Duplicate witnesses cannot count as independent evidence. No physical or joint qualification follows from sampled feasibility.

The status text alone is insufficient. At 3, branch and cycle incumbents cost .238531 and .223988 versus .223351 for the path. Both solver results have status zero, but their lower bounds (.222865 and .222961) still overlap the path cost. The .10 relative tolerance applies to an objective including the constant flag term. Retain unresolved status. No solver infeasibility claim here is an exact mathematical proof.

## What the projection minimized

For interval length L, gate g and binary choice b, the distance numerator is the sum of L times |b−g|. Holding gates fixed, selecting an interval changes its term by L times (1−2g). Thus 985/1,004 intervals cost more when selected. In 26/36 slots every interval has a positive cost. The fractional length target was 20 per slot. Summing lengths against [the archived bits](../response-audit-20261217-12/alphabet/birth.json) gives 413.783 units selected out of 720 targeted, with all 36 below target. Only 7 of 101 selected intervals reached .5. Physical requirements can force costly selections.

Let μ be the length-weighted gate mean in a slot. The coefficient equals (1−2μ) + 2(μ−g). The first term penalizes total selected length in every slot, ranging from .419 to .624 before length weighting. The second encodes relative gate preference. Of the conditional incumbents, 26/28 branch and 13/15 cycle witnesses are longer than the archived choice. For example, the branch at L and both queries at P return shorter supports yet still cost more. Length cannot account for every rejection. These are exploratory comparisons of fixed witnesses. Test the two terms prospectively against the best accessible path and feature supports before attributing selection to either term. Do not alter production objectives.

## Independent observation checks

![Same saved raw and minimized masks](twins.png)

[Exact witness replay](twins.json) · [Cavity counts](cavities.json)

At the recorded offsets D/6, 4/5 and 5/6 each lack exact raw graph equivalence and acquire it after minimization. That identifies the stage of these exact matches. It does not establish that the raw scores passed or that the filled regions were equivalent. All eight additional failing pairs at nonzero offsets involve slot P, paired with C, D, F, K, R, 3, 7 and 8. These failures are concentrated in one slot.

All five apparent post-thinning losses at 18 and 24 px are explained by grouping diagonally adjacent bounded background pixels together. Two independent four-connected background counts preserve both holes in these views. The original mixed convention merges them. The 14 px loss at optical filtering persists. Use a separate four-connected count for attribution, preserve the legacy veto and require prospective comparison before any measurement change. Cavity counts do not establish correct junction placement or branch incidence.

## Provenance and decision

Archive 8f69bfea is one commit beyond request f644f0e6 on ec1c5e8c. First attempt, GitHub-hosted Ubuntu 24 x64, [Python 3.13.5 and locked dependencies](provenance.txt). The [manifest](SHA256SUMS) covers eight payloads. [141 tests](tests.log) passed. Graph and path replay, archived nominal and offset flags, recorded witnesses and dense maxima were checked. Replay took 11.60 s, mask verification 2.50 s, total 35.85 s, peak 421,632 KiB. 72 conditional calls. No new glyphs, rendering, extractions or searches over transformations.

[Next audit](../../../PROJECTION_ATTRIBUTION.md) separates the length term from relative allocation and tests the sampled restrictions behind the 29 infeasibility reports. This closes a question about the exposed full-size diagnostic only. Keep representative intervention and feasibility controls as the prerequisite for autonomous construction. No second alphabet, topology quota, gate change or reading claim.
