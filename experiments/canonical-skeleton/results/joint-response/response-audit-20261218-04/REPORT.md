# C3. Junction spacing helps, placement still changes the decision

[Run 50255722663](https://github.com/Kommynct/orthography/actions/runs/50255722663) · [Protocol](../../../JUNCTION_RESPONSE.md) · [All 22 groups, axes and masks](GALLERY.md) · [Worst matches](witnesses.png) · [Summary](summary.json) · [Changes](contrasts.json) · [Scale effects](scales.json) · [Junctions](junctions.json) · [Manifest](SHA256SUMS)

**Repeated repair failed.** Changing the T to three equal angular gaps clears all 25 / 21 conflicts with the extended H. At the original placement six different comparisons fail. At the shifted placement two groups clear every comparison and retain the required connections. The bend is optional there. Neither result establishes autonomous discovery.

## Endpoints

Suffix 1 moves the H by (+.10, −.10) analysis units. Slots 0–3 are the segment or bend, junction, closed loop and H. Every group passes the physical, legacy, affine and supported piecewise-linear checks used here. Counts are failing rows out of 2,922, with independent offsets on both sides. A retained group must also preserve the specified relationships.

| Group | Failures 0 / 1 | Peak 0 / 1 | Relationships retained 0 / 1 |
|---|---:|---:|---|
| line | 437 / 500 | .817974 / .817974 | no / no |
| bend | 36 / 27 | .962282 / .962282 | no / no |
| tips | 462 / 458 | .817974 / .817974 | yes / yes |
| both | 25 / 21 | .779372 / .771169 | yes / yes |
| fanLine | 0 / 63 | .737259 / .754900 | no / no |
| fanBend | 36 / 27 | .962282 / .962282 | no / no |
| fanTips | 6 / 0 | .752956 / .738810 | yes / yes |
| fanBoth | 6 / 0 | .752956 / .738810 | yes / yes |
| turn | 4 / 3 | .759335 / .752283 | no / no |
| slide | 15 / 7 | .753051 / .751750 | yes / yes |
| centered | 9 / 24 | .762403 / .751311 | yes / yes |

The T and the redistributed junction each preserve three linked terminals in all 27 raw and 27 minimized views. Their widest measured gaps span 166.26–183.15° and 124.83–136.30° respectively. All arm lengths and radii match. The filled area changes from 38.3165 to 38.6526. Rotation alone retains the strict junction witness in only 11/27 views of each kind. Failure of that sufficient test can reflect ambiguous junction pixels. Translation alone and restoring the original axis centroid both fail to clear the group. Recentring the redistributed junction changes the result at placement 1.

## A single rendering explains all six new failures

For the T and extended H, all 25 / 21 C2 failures require one of the two extreme aspect ratios on this grid. Recomputing both directions with the other 1,104 transformations yields zero. The six new failures also require an extreme ratio. This is attribution only. Keep all 1,200 transforms binding.

All six involve slots 1 and 3 at 14 px after minimization. Junction offsets 0, 2, 3, 4, 6 and 8 fail against the same **nominal H at offset 0**. Four rows are in the initial partition and two in the additional partition. Both endpoints preserve their connections. The worst match maps the H to junction offset 3 via transform 204, scales .67 and 1.50 with a 180° rotation. The shifted worst match uses the same transform and junction offset, now H offset 6. Its margin is only .001190. [Original views](fanBoth0-audit-minimized.png) · [Shifted views](fanBoth1-audit-minimized.png).

The shifted nine-offset grid omits the original center. Reintroducing it by applying (−.10,+.10) to the shifted H is a known replay check. It must be kept separate from prospective evidence about other offsets.

## What the paths prove

Changing the junction alone clears 437 old failures without breaking a pass at either placement. At placement 0 this reaches zero numeric violations while the original H still loses its connections in four minimized views. That endpoint cannot qualify. No other vertex is reachable from line0 even allowing all three edits and reversals. No clean vertex exists there.

At placement 1, line → fanLine → fanTips clears 437 and then 63 failures with single edits. Reaching fanBoth requires width two under the measured strict descent rule. The step fanTips → fanBoth has no positive excess left to reduce. That explains why the minimum width for the named endpoint differs from the minimum width for any clean endpoint. No evidence here requires three simultaneous edits. The common protected paths across both placements end at fanLine.

## Verification and decision

[164 tests](tests.log) passed in 26.187 s. First [hosted run](provenance.txt), Ubuntu 24 x64, Python 3.13.5. Request e6f4f394, source e1f5f3e1, archive 5351de9a. Eight C2 score replays and all five-to-nine overlaps had zero discrepancy. 1,232 renders, 3,696 extractions per kind, 2,904 dense blocks, 438,504 initial and 1,414,248 full scores. Initial and full directed evaluations 24,957,600 and 75,349,200. Independent maxima and recorded winners match all flags within 9.19e−7. Through summary 288.36 s, peak RSS 695,764 KiB.

Close this hand-specified edit family. Preserve score progress, relationship survival and eligibility as separate decisions. [D1 draft](../../../PLACEMENT_TRANSFER.md) tests whether the measured opportunities survive fresh placements, including an earlier repair from a different mechanism. No tuning or inventory growth. General curved equivalence and human reading remain open.
