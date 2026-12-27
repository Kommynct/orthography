# D8. The stem survives and the new loop matches the open arc

[Protocol](../../../ENCLOSURE_REPAIR.md) · [Source](https://github.com/Kommynct/orthography/commit/024c4d0894948094b67ad7d4314234d0cc44ad0f) · [Request](https://github.com/Kommynct/orthography/commit/9f0995118b7fb4884a7b1ea5c03db8b8a6ddd529) · [Run 52039645913](https://github.com/Kommynct/orthography/actions/runs/52039645913) · [Archive](https://github.com/Kommynct/orthography/commit/ab0ae2fbe156905a1664a67cbd9870d51229127d) · [Manifest](SHA256SUMS)

**Reject both groups and roll back.** The edit closes the left side, preserves its projecting stem and repairs all 6,535 failures against the junction. But it breaks 687 of the 13,070 passing incident comparisons, all against the open arc. The arc also acquires two junction pixels in each of three minimized masks. The new generating-axis failure survives any explanation confined to visible extraction.

![Actual controls, starting group above the edited group](controls.png)

[Generating axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [All placements and overlays](GALLERY.md) · [Indices](index.json) · [Decision](control.json)

## Evidence for and against closure

Both groups pass the physical, legacy, export, continuous and supported exact checks. No failures between the three fixed rivals. Fixed score drift is zero. The [restart](restart.json) verifies a new cavity, positive bounded area gain and an exported symmetric difference of 16.8538 square cell units. One degree-three junction retains its location as the other two arms meet. All 198 matched slot 0 extractions support this change. The full placement panels preserve the bridge to the tip and the cavity, including at 14 px. The other unrooted loop stays distinguishable.

| Pair | Initial failures | Final failures | Final axis | Final peak |
|---|---:|---:|---:|---:|
| [0–1](pair-0-1.png) | 6,535 | 0 | .614112 | .727451 |
| [0–2](pair-0-2.png) | 0 | 687 | .760526 | .768170 |
| [0–3](pair-0-3.png) | 0 | 0 | .452314 | .540601 |
| [1–2](pair-1-2.png) | 0 | 0 | .480984 | .635528 |
| [1–3](pair-1-3.png) | 0 | 0 | .281921 | .353611 |
| [2–3](pair-2-3.png) | 0 | 0 | .488053 | .548947 |

Each pair has one axis and six channels at 33² placements. Each group has 39,210 rows. The first five offsets give 150 then 18 visible failures. The original nine give 486 then 50, and the remaining placements give 6,048 then 636. One axis fails at each end on different pairs. All three family excesses fall. The overall drop of .223281 cannot compensate for the lost passes.

- [Repaired row 1774](repaired.png). At 14 px minimized, placements 20 and 24, the starting fork matches the three-way hub at .991451. The same row ends at .625688 with the opposite direction winning.
- [Lost row 11084](lost.png). At 24 px raw, placements 5 and 27, the match rises from .592018 to .768170. Transform 162 puts the projected stem above the arc and aligns one side of the cycle with the arc. New raw failures by increasing size are 26, 208 and 442. Minimized counts are 0, 2 and 8. Both views involved retain the required features in **every** new visible failure.
- [First independent support exclusion](start-guards.json). At placement 11 and 24 px, then 17 and 29 at 18 px, the minimized arc has two junction pixels near its apex. It retains two tips, depth, one component and no holes. Raw extractions pass. The same three losses recur in the [end](end-guards.json). The galleries show the arch but cannot certify pixel incidence. No observer change can resolve the axis conflict.
- [Witnesses](measurement.json). Of 156,840 directional maxima, 9,544 have multiple exact winners and 23,628 have multiple transforms within 1e−12. Two direction gaps are at most 1e−12. Across states 18,680 reduced winners change direction or transform, including 4,390 direction changes. No winner is presumed unique. [Result bytes](state.json) equal the initial bytes.

## Verification and decision

[227 tests](tests.log) passed in 37.265 s. [Provenance](provenance.txt) records attempt 1, public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked CPU wheels. [132 s](elapsed-seconds.txt) excluding tests. Primary 63.487 s, 504,560 KiB peak, including 23.506 rendering, 14.205 guards and 25.510 scoring. Restart 61.271 s, 538,972 KiB, including 22.762 rendering, 15.012 guards and integrity and 23.497 scoring. Two passes cover 528 placements and 1,584 masks of each type. Each scorer reused 638 of 1,592 point requests and evaluated 180,249,600 directed transform scores. [Independent verification](verification.json) reproduces all 78,420 rows, both directional maxima and both selected scores with maximum error below 9e−16 and identical flags. Shared rendering and extraction remain a limitation.

Retire this exposed test. It cannot establish incapacity or reading behavior. Test [two opposed counters](../../../OPPOSED_COUNTERS.md) in one new joint group. Ask whether a loop concentrated on just one side can still match the new distribution across a bridge. Require a separate cavity at each end in every view. Keep all vetoes.
