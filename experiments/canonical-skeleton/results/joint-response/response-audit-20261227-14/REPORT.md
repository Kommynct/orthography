# D18. Both individual changes break the same protected pair

[Common protocol](../../../GENERATED_OPPORTUNITIES.md) · [Frozen design and draw](draw.json) · [Factorial rule](../../../JOINT_FEASIBILITY.md) · [Source](https://github.com/Kommynct/orthography/commit/2a97a8e4244c53d701e097777f90da9c7312e420) · [Request](https://github.com/Kommynct/orthography/commit/199222933149508c31d4f4981d85349b701df44d) · [Run 52051394280](https://github.com/Kommynct/orthography/actions/runs/52051394280) · [Archive](https://github.com/Kommynct/orthography/commit/55e2087847465c5fccc9ee419d5edd0fd9eed755) · [Manifest](SHA256SUMS)

**Only the direct change repairs this case under protection.** The first slot initially conflicts with the projecting return in slot 2. Slot 1 has no failure. Both edits must be available together despite that absence. This rules out freezing every currently clear identity for this pair of commands.

![All four states including the two unsafe first steps](controls.png)

[Axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Every offset, pair and witness](GALLERY.md) · [Rows](index.json) · [Decisions](control.json)

## Four states and five isolated transactions

All physical, legacy, continuous and exact checks pass in every state. Both interventions are confirmed on both envelopes, fine and export and in 198 matched extractions each. Area of slot 0 changes from 24.1597 to 63.7915, slot 1 from 59.4152 to 64.6628. Symmetric differences 71.2661 and 52.1911. Inspection confirms the attachments, vacancies and extrema across the offset panels. The few jagged raw tips remain connected. No further visual exclusion.

| State | Failed pairs | Axis | First 5 visible | First 9 visible | Additional | Total | Peak |
|---|---|---:|---:|---:|---:|---:|---:|
| [00](00-guards.json) | 0–2 | 1 | 150 | 486 | 6,048 | 6,535 | .845131 |
| [10](10-guards.json) | 0–1 | 1 | 150 | 486 | 6,048 | 6,535 | .944078 |
| [01](01-guards.json) | 0–1, 0–2 | 2 | 300 | 972 | 12,096 | 13,070 | .902357 |
| [11](11-guards.json) | none | 0 | 0 | 0 | 0 | 0 | .733532 |

| Edge | At risk | New | Repaired | Peak excess drop | Winner changes | Direction changes | File |
|---|---:|---:|---:|---:|---:|---:|---|
| 00→10 | 13,070 | 6,535 | 6,535 | −.098947 | 19,605 | 19,491 | [Rollback](00-10-state.json) |
| 00→01 | 19,605 | 6,535 | 0 | −.057226 | 18,450 | 4,891 | [Rollback](00-01-state.json) |
| 10→11 | 13,070 | 0 | 6,535 | .204078 | 19,605 | 4,986 | [Replace](10-11-state.json) |
| 01→11 | 6,535 | 0 | 13,070 | .162357 | 19,605 | 19,584 | [Replace](01-11-state.json) |
| 00→11 | 26,140 | 0 | 6,535 | .105131 | 32,675 | 24,475 | [Replace](00-11-state.json) |

A second step works from either saved intermediate. Neither intermediate can be reached with protection. Opening alone trades every original failure for a new one. Division alone starts with zero incident failures and breaks exactly the same passes. All 6,535 [shared pair](pair-0-1.png) rows have failure bits 0110 in 00, 10, 01, 11 order. Each of the other 15 patterns occurs zero times. Witness overlap is complete. Absolute mixed difference peaks .7059654809741216 and .7059654809741218. Outside that pair it stays within 4e−12. Fixed drift is zero.

[Row 606](lost-10.png) at 14 px raw rises from .426665 to .944078 or .884979 before returning to .710916. [Row 122](lost-01.png) goes .428441, .926614, .902357, .726835. The [final peak](witnesses.png) maps 0 at offset 4 onto 1 at 22 by transform 960, 14 px raw. It clears .74 by .006468. Direct excess gains for axis, original visible and additional visible are .056067, .094397 and .105131. All accepted files equal the same endpoint, SHA-256 b92875d6912503b2a85d48ff39c5a1b0719f2a962398558e8982673c4123617e.

## Cost and scope

[253 tests](tests.log) passed in 72.326 s. [Provenance](provenance.txt) records attempt 1, public hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked wheels. [305 s](elapsed-seconds.txt) excluding tests. [Primary](primary-cost.json) 152.043 s and 549,068 KiB peak, including 71.385 rendering, 40.071 guards and 40.084 scoring. [Restart](restart.json) 139.908 s and 570,580 KiB, including 66.657 rendering, 46.135 guards and integrity and 27.115 scoring. Two passes total 1,056 placements and 3,168 masks per type. Each scorer reused 2,081 of 3,184 point requests and evaluated 240,963,600 directed transform scores.

[Verification](verification.json) reproduced 156,840 rows and 313,680 directional maxima and primary choices within 2.45e−15 with identical flags. [Turnover](turnover.json) records 46,348 exact ties and 69,424 within 1e−12, no direction gap within tolerance. The independent scorer shares geometry, rendering, extraction and guards. Rows are dependent.

Only the supplied pair of changes is covered. Another operation could repair the same group unilaterally. Retire this problem. Test small and large thickness steps, pure refinement and signed versus axis access on a single fresh problem before blind recovery.
