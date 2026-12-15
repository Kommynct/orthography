# Phase224 — completed boundary-conforming access

[Run 49490472424](https://github.com/Kommynct/orthography/actions/runs/49490472424), source/request 338f96463cb6a5a73d7c0c2512b0fd78ee213e9a. 65/65 tests passed. [Summary](summary.json).

Both frozen contour partitions reconstructed all 186 controls without errors. Target region topology 186/186, patch overlay topology 186/186, six actual skeleton topology rows 1116/1116 for each partition. Worst relative symmetric difference 4.47664e-10 (2-unit/1e-9) and 5.04919e-11 (1-unit/1e-10). Largest native Cairo pixel discrepancy .058824; matching topology does not certify exact raster parity. All three filled reference/replay galleries visually reviewed.

The historical DejaVu lowercase i now has identical target/replay skeleton topology under all five tested physical phase offsets, in both Cairo and diagnostic exact pixel integration. At +/- .05 x-shifts, source filtered solid retains two components but normalized solid has one in both target and replay. This establishes sensitivity in optical normalization, not a residual reconstruction mismatch; preserve the observer and test phase stability on constructed candidates. Worst exact-area pixel discrepancy for this control ~1.775e-9.

Boundary-conforming access uses explicit contour crossings and sign classification; not general scalar-only inverse reconstruction or proof of all possible geometric configurations. No autonomous construction tested. Proceed to bounded four-identity target-free search with [Phase225 protocol](../../../AUTONOMOUS_FREE_GEOMETRY_PROTOCOL.md). No formal threshold changes or recognition claims.

[DejaVu](dejavu-sans-mono-reference-replay.png) · [Liberation](liberation-mono-reference-replay.png) · [Noto](noto-sans-mono-reference-replay.png).
