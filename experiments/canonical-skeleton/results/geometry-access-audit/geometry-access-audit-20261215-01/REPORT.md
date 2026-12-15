# Phase223 — completed geometry numerical isolation

[Run 49488335117](https://github.com/Kommynct/orthography/actions/runs/49488335117), source/request 6cbd13befed20edd976e1bb791c337f82f45dc86. 61/61 tests passed; 186 controls, zero extraction errors. [Summary](summary.json).

| Stage | Target topology matches | Patch topology matches | Skeleton topology changes |
| --- | ---: | ---: | ---: |
| Direct .125 mesh | 181/186 | 186/186 | 2 |
| Legacy overlay | 172/186 | 177/186 | 2 |
| Common 1e-9 overlay | 181/186 | 186/186 | 2 |
| Check 1e-10 overlay | 181/186 | 186/186 | 2 |
| Refined .0625 direct mesh and common overlay | 15/16 | 16/16 | 2 |

No snap-rounded mesh input topology changes at either precision. Max common-grid overlay area discrepancy 2.476e-8, check grid 2.906e-9 physical square units. Legacy area discrepancy ~1.46e-15 does not certify topology. Legacy replay differs slightly in sliver counts from Phase222 (14 rather than 15 target mismatches); preserve both. The isolated Boolean defect is eliminated across this panel by common precision, not by deleting small parts.

Direct .125 mesh defects: DejaVu k, Liberation d, Noto A/W (extra counters), Noto X (extra component). All five resolve in refined mesh, but a new extra counter appears in Noto k; dense vertex-only interpolation is not generally topology preserving. Both optical topology changes persist in DejaVu i at 14/raw and 14/minimized, even with refined mesh and correct filled topology. Inspected three filled reference/replay galleries and DejaVu 14px minimized gallery.

All 186 legacy curve flags include per-cubic length <1.5; 17 signed replay coverage flags, zero sweep coverage flags and zero relative-speed/sample-turn flags. Coherent physical path length remains <1.5 in 36, with max subdivision-induced integrated length change 1.422e-14. Parameter subdivision is not structural complexity. Fixed-radius replay coverage is not evidence of inherent redundant geometry. No formal gate changed; no autonomous search or alphabet. Follow [Phase224 boundary-conforming protocol](../../../BOUNDARY_ACCESS_PROTOCOL.md).
