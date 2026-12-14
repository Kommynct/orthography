# Phase207 — vector geometry and feasibility success, incomplete constructor

[Run 49316115942](https://github.com/Kommynct/orthography/actions/runs/49316115942), archive 81fca87f9bcf6d07520c23e2d789f26794bdc73b. 23/23 tests, 36 pins, three fonts. [Summary](summary.json), [geometry](controls.png), [minimized skeletons](minimized-controls.png).

7/7 geometry reachability controls passed (variable radius, branch, ring, disconnected, fill, cut, sever); adaptive coarse/fine topology stable 4/4, max Hausdorff .01862 on 24-unit em. Exact polygon vector exports used 36/36: max native selected-vs-exact pixel area MAE .000782. Fitted line/cubic export failed strict geometry parity 36/36; preserve exact polygons, no compact curve claim.

| Group/advance | Addition max similarity | Restored add | Restored signed |
|---|---:|---:|---:|
|0/18|.794935|.757857|.754133|
|0/22|.975258|.733048|.725315|
|1/18|.858201|.737141|.812363|
|1/22|.979226|.845122|.756456|

Legacy fine .74 flag count zero in 3/12: 0/22/repaired_add, 0/22/repaired_signed, 1/18/repaired_add. Two connected groups, one scattered fragments (rejected despite gate pass). No alphabet or acceptance. 54/64 proposals rejected without repair, 1/128 with repair. Some final ink saturates area ceiling; repeated hooks, triangular loops and overlap remain. Signed arms often exploit splitting and detached filled blobs. This requires constructive cohesion preference and joint empty-state access, not more aggressive cuts. Wider advantage inconsistent; no production width decision.

[Phase208 protocol](../../../JOINT_BIRTH_PROTOCOL.md): six anonymous jointly birthed controls, contrast vs cohesion preference under matched access, separate whole-graph relation evidence, unchanged legacy gates.
