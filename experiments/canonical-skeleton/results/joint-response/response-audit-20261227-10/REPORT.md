# D14. A supported improvement with one uneditable conflict

[Protocol](../../../OPEN_CHORD.md) · [Source](https://github.com/Kommynct/orthography/commit/1e6dafddbfa0680f2d26d7271e464993095d80ed) · [Request](https://github.com/Kommynct/orthography/commit/07154101cb522748b4bd86d1f9e06e6a27570a19) · [Run 52047032016](https://github.com/Kommynct/orthography/actions/runs/52047032016) · [Archive](https://github.com/Kommynct/orthography/commit/0fbb474f5b3cf459f8e0d85b6549edd0ec3c10f5) · [Manifest](SHA256SUMS)

**Protected progress. Roll back.** The opening repaired all 6,535 incident failures and preserved all 13,070 incident passes. Of 39,210 comparisons, 16 still fail. Both states of this binary experiment are fully supported. Neither is feasible. That settles a finite negative for this command, even with real progress.

![Opening part of the chord](controls.png)

[Axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [All offsets and witnesses](GALLERY.md) · [Index](index.json) · [Decision](control.json)

## Where the edge stops

Both [start](start-guards.json) and [end](end-guards.json) pass the physical, legacy, affine, exact and support checks. Both envelope bounds, fine and exported paths confirm the intended switches. Area 29.9440 → 58.3661, symmetric difference 48.6172. All 198 matched extractions support the transition from two tips straddling the opening and root to one returning path with the extension intact. Visual review confirms the central vacancy and no additional losses in the fork, linked cycles or oval.

| Pair | Initial failures | Final failures | Final axis | Final peak |
|---|---:|---:|---:|---:|
| [0–1](pair-0-1.png) | 0 | 0 | .590739 | .666369 |
| [0–2](pair-0-2.png) | 6,535 | 0 | .585881 | .628813 |
| [0–3](pair-0-3.png) | 0 | 0 | .520982 | .607053 |
| [1–2](pair-1-2.png) | 0 | 0 | .638035 | .673095 |
| [1–3](pair-1-3.png) | 0 | 0 | .295576 | .360578 |
| [2–3](pair-2-3.png) | 16 | 16 | .685584 | .740397 |

[Row 6993](repaired.png), 14 px raw at offsets 13 and 28, drops from .906530 to .598334. [Row 35090](witnesses.png), 18 px raw at 7 and 5, reaches .7403969920498412 as transform 234 compresses the oval onto the linked pair. Eight raw and eight minimized 18 px comparisons fail, all supported. The first five placements miss every residual failure. Axis counts fall from 1 to 0, first five visible 150 to 0, first nine 494 to 8, remaining 6,056 to 8. Overall excess drops .1661332339. Fixed score drift zero. Slot 2 is the only common endpoint of the starting conflicts. The tested intervention cannot affect 2–3. [Result](state.json) equals the original bytes.

## Verification

[246 tests](tests.log) passed in 48.408 s. [Provenance](provenance.txt) records attempt 1, public hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked wheels. [141 s](elapsed-seconds.txt) excluding tests. [Primary](primary-cost.json) 66.722 s, peak 502,368 KiB including 22.326 rendering, 18.441 guards and 25.608 scoring. [Restart](restart.json) 64.542 s, peak 538,684 KiB including 21.267 rendering, 20.016 guards and integrity and 23.258 scoring. Total 528 placements, 1,584 raw and 1,584 minimized masks. Each scorer reused 690 of 1,592 point requests and evaluated 161,112,000 directed transform scores.

[Independent verification](verification.json) reproduced 78,420 rows, 156,840 directional maxima and both selections within 1.45e−15 with identical strict flags. 15,735 exact and 24,721 within-tolerance directional ties. 72 direction gaps within 1e−12. 18,606 reduced winners change including 12,845 directions. Shared rendering, extraction and support code limit the inference. No general capacity or discovery claim.

Retire both groups. Reuse this negative to check geometry-derived certification and rollback. Replace manual coordinate selection with [one generated experiment](../../../GENERATED_OPPORTUNITIES.md) where both the broad cycle and the linked endpoint are part of the change. Test whether reallocation of curvature clears the conflict without loss of actual open space.
