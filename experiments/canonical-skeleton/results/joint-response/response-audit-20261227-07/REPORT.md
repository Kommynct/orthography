# D11. Six rounding errors explain two broken lines

[Protocol](../../../EXACT_REDRAW.md) · [Source](https://github.com/Kommynct/orthography/commit/48c90a7b7f58bb415b4255cdb015181da8985a25) · [Request](https://github.com/Kommynct/orthography/commit/9d070b0e1c7797853e29d9ae8bd9dc74be7ce87e) · [Run 52043536372](https://github.com/Kommynct/orthography/actions/runs/52043536372) · [Archive](https://github.com/Kommynct/orthography/commit/1302d8668fbd0cf4181065b09b79c12b592968c9) · [Manifest](SHA256SUMS)

**Keep the original rejection.** At each of the two affected placements, rounding a constant coordinate three times to the wrong pixel adds three tips and three junctions. Exact interpolation and rounding recover a straight line. No comparison crosses .74. This is a defect in the redraw calculation, with a measurable consequence for structural support. [D10](../response-audit-20261227-06/REPORT.md) still establishes only endpoint feasibility.

![Ten archived comparisons with original, exact and difference masks](rounding.png)

[Matched traces](rounding.json) · [Arithmetic work](redraw-work.json) · [Both decisions](paired.json) · [Groups and witnesses](GALLERY.md) · [Complete row index](index.json)

## First divergence

Slot 0, 14 px, offsets 19 and 31. In both cases one accepted straight span connects (31.5,14) to (31.5,49). All 72 samples have exactly the same first coordinate in real arithmetic. At positions 5, 9 and 31 the original expression gives 0x1.f7fffffffffffp+4, one binary64 step below 31.5. Those samples round to 31. The correct half-even choice is 32. The original redraw occupies 39 pixels, the corrected one 36. Each raw and corrected skeleton has two terminals and zero junctions. The original minimized counts are five and three. Fit, pruning and fallback do not explain the discrepancy.

Both exact implementations agree on all 29,981 sample positions in 792 primitives in a full pass. There are six changed coordinates. Original masks and decisions reproduce. Ink and raw pixels are unchanged. No other minimized mask changes. **All eight curved comparison cases remain unchanged**, including the earlier extra junctions. The arithmetic correction cannot guarantee incidence preservation on curves.

## Scope of the difference

| Quantity | Original | Exact alternative |
|---|---:|---:|
| Unsupported extractions at start | 2 | 0 |
| Failures at start / end | 13,070 / 0 | 13,070 / 0 |
| Starting peak for 0–1 | .858353 | .856930 |
| Overall peak at start / end | .932701 / .722664 | .932701 / .722664 |
| Simulated replacement | No | Yes |

The two masks affect 198 incident rows. All 198 scores move by more than 1e−12, by at most .032869. No new or cleared flags between observers. Under exact redraw the hinge would clear all initial failures, preserve all 6,535 incident passes and remove .192701 of excess. [Alternative transaction](control.json) and [its state](state.json) are isolated. [Binding rollback](binding-state.json) preserves the original starting bytes. All actual group and offset panels were checked against D10, with changed panels inspected directly. The [pair overlay](pair-0-1.png) and aggregate scores alone would miss the incidence defect.

## Verification and cost

[237 tests](tests.log) passed in 55.387 s. [Provenance](provenance.txt) records attempt 1, public hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and the locked packages. [Elapsed](elapsed-seconds.txt) 169 s excluding tests, including auxiliary traces on ten cases. [Primary](primary-cost.json) 82.101 s, 501,924 KiB peak, including 23.297 rendering, 20.674 guards and 37.701 scoring. [Restart](restart.json) 73.233 s, 531,776 KiB, including 22.431 rendering, 21.788 guards and integrity and 29.014 scoring. The two full passes total 528 placements and 1,584 masks of each type. Each scorer reused 696 of 1,592 point requests and evaluated 158,899,200 directed transform scores.

[Independent verification](verification.json) reproduced all 78,420 rows, 156,840 directional maxima and selected scores within 1e−15 with identical flags. 18,031 exact and 24,777 near ties within 1e−12. 19,179 reduced winners change between hinge states, 7,249 in direction. The arithmetic oracle is independent of the integer implementation. Shared fitting, extraction and rendering remain limitations.

Preserve the optional correction and regression. Keep the original observer binding. Next test [one projecting stem](../../../PROJECTING_STEM.md) on disjoint geometry to establish whether a complete physical repair is possible.
