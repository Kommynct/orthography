# Phase203 — transform-constrained skeletons: REJECTED

[Run 49285676746](https://github.com/Kommynct/orthography/actions/runs/49285676746), archive 27b0c7371f86285a5755528f5599ac8da9065021, 41/41 tests, 35 input pins, all native and legacy audits complete. [Chart](chart.png), [24px specimen](specimen-24px.png), [minimized skeletons](extracted-skeletons.png), [full summary](summary.json). All 36 identities and 630 pairs evaluated. Both charts/actual native specimen shown to user. No human outcomes, protected access, fit or qualification.

| Transform comparison | Phase202 corrected replay | Phase203 |
|---|---:|---:|
| Finer continuous centerline sweep, collisions above .74 | 581 | 400 |
| Finer maximum | .94635 | .91048 |
| 14px minimized collisions | 35 | 24 |
| 14px raw collisions | 22 | 32 |
| 24px minimized collisions | 9 | 11 |

Search maximum .99655→.81691; coarse grid collisions 621→201 over 3,600 joint proposals, 378 accepted. Fine sweep exposes missed transforms, especially u/7 (.91048, reflected, independent-axis scaled, 165°), p/7 (.90759), i/7 (.88327). Legacy 14px minimized b/s .93514, k/s .93421. Diagnostic threshold unchanged .74. Exact raw/minimized audit now runs for all 36 at all three scales. **Transform gate failed.** 21/36 graphs have more than one component; cohesion was sacrificed under lexicographic collision-first search. Forms remain irregular, fragmented and prone to simplified line/hook collisions. Native strong-blur optical zero nonpositive rows, pixel 8 and shift-tolerant 15; erosion optical 7, pixel 35. No numerical result overrules the visual rejection; no geometry reuse.

Next: score actually rendered, optically simplified skeletons during joint construction (not just mathematical graph), retain explicit transform checks and stronger center/size/cohesion/overlap preferences. Separate construction heuristic from unchanged noncompensable diagnostic collision threshold. [Phase204 frozen protocol](../../../VISIBLE_SKELETON_PROTOCOL.md).
