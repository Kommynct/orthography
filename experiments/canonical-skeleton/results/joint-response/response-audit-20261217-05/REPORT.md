# Terminal reroute clears the measured conflicts at both placements

[Protocol](../../../TERMINAL_PLACEMENT.md) · [Source](https://github.com/Kommynct/orthography/commit/00d073585913d09eb8e4491a8e9c226a9e8f9ca3) · [Request](https://github.com/Kommynct/orthography/commit/c656c9866eeee34b84d053983687424bd8bd4ea7) · [Run](https://github.com/Kommynct/orthography/actions/runs/50064486270) · [Archive](https://github.com/Kommynct/orthography/commit/2f95e6e38c5d0026dd4e0022aa9530e42ec43c85) · [101 tests](tests.log) · [Summary](summary.json) · [Provenance](provenance.txt)

**Decision.** A specific stroke edit repaired the comparisons independently of the tested rigid shift. Keep this as an exposed positive control. Reject recentering alone as the explanation. The measured gain varies with placement. No optimizer or inventory advances.

The [mixed audit](../response-audit-20261217-04/REPORT.md) found one common block 2 edit across all 33 passes. Compare the two actual terminal curves in the same state 13 context. S uses option 16 and T option 23. Placement 1 moves the unchanged trunk by (+.276942231,+.297511662) in the analysis cell relative to 0. S0 and T1 are the archived placements. S1 and T0 isolate translation. No change to blocks 0, 1 or 3.

![Four actual groups. Only the third control changes.](controls.png)

**Visual review.** The third control’s short downward hook becomes a longer, nearly horizontal left arm. The overall three-way junction survives. In the original shape some minimized views already straighten the hook. The outer ends and arm lengths still differ. The gap between generating paths does not imply a gap in the ink. The bend, counter and single stroke in the other columns remain visually consistent. [Every group, generating paths, raw and minimized views at 14/18/24 px, all 13 offsets](GALLERY.md).

| Group | Pair 2,3 visible max | Whole group max | Initial flags / 900 | Additional / 2,016 | Outer / 3,168 | All flags / 6,090 |
|---|---:|---:|---:|---:|---:|---:|
| S0 | .759411 | .768127 | 5 | 18 | 10 | 33 |
| S1 | .764295 | .764295 | 9 | 12 | 14 | 35 |
| T0 | .721543 | .730125 | 0 | 0 | 0 | 0 |
| T1 | .736902 | .736902 | 0 | 0 | 0 | 0 |

All six axis rows pass in every arm. Their maximum falls from .710984 to .679831. The primary 1,014-row pair maximum improves by **.037868** at placement 0 and **.027393** at placement 1. Difference −.010474. Neither shape change breaks a passing row. The historical diagonal S0 to T1 improves the pair by .022509 and the group by .031225. T1 has only .003098 margin to the .74 ceiling. A translation of the original alone lowers the group maximum by .003832 yet breaks 33 passing rows, repairs 31 and worsens the target pair. This makes a useful negative control for peak-only acceptance.

![Actual fields at the four measured worst comparisons for blocks 2 and 3](witnesses.png)

**Independent checks.** [S0](S0-guards.json), [S1](S1-guards.json), [T0](T0-guards.json), [T1](T1-guards.json) pass the nine-offset local, legacy, region and supported PL checks. No component or hole mismatches or PL copies across 13 offsets. One incidence exception in the third control’s 312 observations. S0 at (−.05,−.05), 14 minimized, has three junction pixels instead of one, still three terminals. This is a pixel count. It cannot establish three physical junctions. T0 and T1 each have one junction pixel and three terminals throughout. General curved affine equivalence remains unresolved.

Exact path and pixel restarts. Zero score discrepancy for archived S0/T1 five-offset comparisons, T1 nine-offset comparisons, unchanged pairs and restart overlap. Independent winner reconstruction errors below 1.77e−7. [Row and transform index](index.json) · [All scores and winners](full.npz). Of 1,264 full-panel point requests, 730 reused exact point arrays. 55,622,400 directed transform scores on the full panel plus 2,899,200 per initial arm. 288 observation renders, 864 raw and 864 minimized masks. Materialization, guards and initial scoring 58.16 s, full scoring 16.60 s, final numerical verification .16 s. Total through summary 74.93 s, peak 476,844 KiB. No search rate applies.

**Limit.** This isolates one whole terminal edit, including the end position and cubic handles. It does not identify the contribution of each parameter or establish how often the feedback rule discovers such an edit. The original guide saw different rivals. The four new offsets stress one identity family. They cannot serve as independent geometric replication. The next decision needs different families, all attempted edits and their matched sources, including invalid edits, with outcomes hidden from proposal logic. Keep historical shapes out of synthesis and preserve formal HOLD.
