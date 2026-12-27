# D9. Both counters survive, but the line matches both kinds of bridge

[Protocol](../../../OPPOSED_COUNTERS.md) · [Source](https://github.com/Kommynct/orthography/commit/bec198359fedb170b6954040a571789e15866902) · [Request](https://github.com/Kommynct/orthography/commit/33b9ea711c38660f8e420dd39486a1523a485a89) · [Run 52040869233](https://github.com/Kommynct/orthography/actions/runs/52040869233) · [Archive](https://github.com/Kommynct/orthography/commit/e93b5eded1cb08dfabe22b498f204196a06ea809) · [Manifest](SHA256SUMS)

**Reject and roll back.** The centered interval and fixed projecting loop fail all 6,535 comparisons. Nothing confined to slot 0 can change them. The short starting stem in slot 0 also disappears from 20 minimized extractions. The two-counter endpoint retains every connection and distinguishes all three closed shapes from each other. Still, it breaks 5,113 passing comparisons against the interval.

![Start above end. The right counter is attached at the original tip.](controls.png)

[Generating axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [All placements and pair overlays](GALLERY.md) · [Row identities](index.json) · [Decision](control.json)

## Two independent exclusions

All local, legacy, export, topology and supported equivalence checks pass. The [restart](restart.json) verifies a second cavity, changed far pole, increasing area bounds and a symmetric difference of 28.2573 square cell units. The visible change cannot be confirmed in every matched pair. At 14 px minimized the first stem is absent at 20 of 33 placements, beginning at 1. The midpoint, terminal and junction are lost together. The first placement still shows a tip. Raw skeletons retain it. The contour counts alone hide this failure. In contrast, every [final view](end-guards.json) supports the intended connections at both ends.

| Pair | Initial failures | Final failures | Final axis | Final peak |
|---|---:|---:|---:|---:|
| [0–1](pair-0-1.png) | 5,875 | 0 | .553516 | .633955 |
| [0–2](pair-0-2.png) | 1,422 | 6,535 | .780236 | .910446 |
| [0–3](pair-0-3.png) | 660 | 0 | .664570 | .717716 |
| [1–2](pair-1-2.png) | 6,535 | 6,535 | .787198 | .850671 |
| [1–3](pair-1-3.png) | 0 | 0 | .473075 | .565109 |
| [2–3](pair-2-3.png) | 0 | 0 | .353246 | .408038 |
| **Total** | **14,492** | **13,070** | | |

Per group 39,210 rows. The five-offset visible subset goes from 328 to 300 failures, original nine from 1,109 to 972, remaining placements from 13,381 to 12,096. Two axis failures at each end. Fixed drift zero. The 7,957 initial incident failures and 11,648 passes give 6,535 repairs and 5,113 new failures. Overall excess falls by .082481 and all family excesses decrease. Protection and endpoint feasibility both fail. [Final bytes](state.json) match the starting state exactly.

- [Apparent repair](repaired.png). Row 14566 goes from .992927 to .711625. The 14 px minimized source at placement 12 has already lost its stem. All 660 initial failures against the plain loop are on unsupported views. Retain them in all totals.
- [Lost pass](lost.png). Row 6891 rises from .738788 to .910446 at 14 px raw, placements 10 and 25. Transform 960 flattens two intact counters along the interval. The [other fixed bridge](pair-1-2.png) also aligns with it. Both pairs fail on generating axes and on every supported final visible row. No correction to the 20 initial views could clear this endpoint.
- [Winners](measurement.json). Among 156,840 directional maxima, 22,339 have multiple exact winners and 25,213 have multiple transforms within 1e−12. There are 109 direction gaps within tolerance. Across groups 17,922 reduced winners change direction or transform, including 7,697 direction changes.

## Verification and decision

[230 tests](tests.log) passed in 66.761 s. [Provenance](provenance.txt) records attempt 1 on public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked CPU wheels. [175 s](elapsed-seconds.txt) excluding tests. Primary 86.650 s, 501,724 KiB peak, including 32.947 rendering, 21.941 guards and 31.357 scoring. Restart 77.228 s, 535,640 KiB, including 31.613 rendering, 24.505 guards and integrity and 21.109 scoring. Two passes, 528 placements and 1,584 masks of each type. Each scorer reused 683 of 1,592 point requests and evaluated 163,688,400 directed transform scores. [Verified](verification.json) both directional maxima and both selected scores in all 78,420 rows. Maximum error below 1.34e−15, identical flags. Rendering and extraction are shared.

Close and retire both groups. The failure graph at the end has a unique one-slot cover, the line. This necessary condition suggests a different intervention. In a fresh group test a [balanced opening at the central joint](../../../BALANCED_HINGE.md) against three independently specified closed rivals. No general capacity or human inference.
