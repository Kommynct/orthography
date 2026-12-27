# D16. The curvature condition preserves support, with 402 conflicts left

[Common protocol](../../../GENERATED_OPPORTUNITIES.md) · [Frozen design and draw](draw.json) · [Source](https://github.com/Kommynct/orthography/commit/368bbc3da1b26dd209c2d355dc7829c49f2ebc5d) · [Request](https://github.com/Kommynct/orthography/commit/a840ceb1ac2b9e6d8144bb5d3212412b325fe426) · [Run 52049443769](https://github.com/Kommynct/orthography/actions/runs/52049443769) · [Archive](https://github.com/Kommynct/orthography/commit/fe4e4489ba0651c29f85afaba920cebbf3978f2c) · [Manifest](SHA256SUMS)

**Protected progress. Roll back.** All 198 matched extractions confirm the change, including the lower poles that failed in D15. Every comparison at risk remains clear. Of 6,535 initial failures, 6,133 clear. Slot 3 can still match slot 0. The two states exhaust this command. Different realizations preclude a causal estimate of the curvature change.

![Generated division under the curvature condition](controls.png)

[Axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [All offsets and witnesses](GALLERY.md) · [Rows](index.json) · [Transaction](control.json)

## What survives

Both [states](start-guards.json) [pass](end-guards.json) physical, legacy, continuous and exact checks. Topology, both vacated extrema and the new crossing agree at both sweep bounds, fine and export and through every stage. Exported area 60.2841 → 65.9466, symmetric difference 53.3766. The attachment and vacancy survive visual review. [Axis row 13070](repaired.png) drops from .981525 to .664526.

| Pair | Final axis | Final peak | Final failures |
|---|---:|---:|---:|
| [0–1](pair-0-1.png) | .566371 | .616819 | 0 |
| [0–2](pair-0-2.png) | .639196 | .651604 | 0 |
| [0–3](pair-0-3.png) | .664526 | .746718 | 402 |
| [1–2](pair-1-2.png) | .593975 | .680839 | 0 |
| [1–3](pair-1-3.png) | .446998 | .571291 | 0 |
| [2–3](pair-2-3.png) | .276277 | .335088 | 0 |

[Row 13567](witnesses.png) transforms the cycle at offset 1 onto the pair at offset 15 with transform 984. At 14 px, scaling by 1.5 and .67 with reflection aligns large parts of both outer paths. The peak is .7467182858393345. The bridge is visible in the overlay. Raw and minimized each fail 201 fully supported comparisons, none at the two larger sizes. Axis counts 1 → 0, first five visible 150 → 0, first nine 486 → 16, remaining 6,048 → 386. All family excesses decrease, overall by .2348070343. All 13,070 incident passes preserved. Fixed drift zero. [Result](state.json) equals the start.

## Verification and next decision

[251 tests](tests.log) passed in 41.838 s. [Provenance](provenance.txt) records attempt 1, public hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked wheels. [128 s](elapsed-seconds.txt) excluding tests. [Primary](primary-cost.json) 60.538 s, 505,068 KiB peak including 18.032 rendering, 13.564 guards and 28.680 scoring. [Restart](restart.json) 59.726 s, 540,872 KiB including 16.760 rendering, 15.578 guards and integrity and 27.388 scoring. Two passes total 528 placements and 1,584 masks per type. Each scorer reused 627 of 1,592 point requests and evaluated 184,359,600 directed transform scores.

[Verification](verification.json) reproduced all 78,420 rows, 156,840 directional maxima and selected scores within 1.00e−15 with identical flags. 11,475 exact and 24,600 near ties within 1e−12, two direction gaps within tolerance. All 19,605 incident winners change including 5,061 directions. Shared renderer and extraction remain limitations.

Retire the draw. The remaining comparison concerns the relationship of two outlines. Generate a different relationship by opening the entire through chord around the outer parallel curve of a scaled hull of ray tips, keeping the linked rival's curvature condition. The rays may now be the most dangerous rival. Keep all comparisons binding.
