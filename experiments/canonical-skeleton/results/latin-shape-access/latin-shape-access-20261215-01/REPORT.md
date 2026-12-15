# Phase222 — completed reference access audit

[Run 49485692100](https://github.com/Kommynct/orthography/actions/runs/49485692100) succeeded; source/request commit f450cb157e8773638e1c2fa3eaef3bceafdde49f. [Summary](summary.json). All 57 regression tests passed. All 186 targets reconstructed without extraction errors.

| Metric | Result |
| --- | ---: |
| Sweep-only region topology | 185/186 |
| Fine signed-region topology | 171/186 |
| Fine raw/minimized skeleton topology | 1114/1116 |
| Mean fine relative region discrepancy | 0.067% |
| Worst fine relative region discrepancy | 0.157% |
| Existing physical-control passes | 0/186 |

Fine spacing .125 physical units. Eight targets excluded by connected-body restrictions (dotted i/j and two zeros). All 186 trigger legacy curve regularity/overlap; other subcategories: radial center 107, connected body 17, extent/area 12, erosion survival 8, centroid 3. Fixed pose/radius is a target-conditioned witness, not proof of intrinsic infeasibility. All three reference/replay galleries were visually reviewed: apparent agreement at chart scale does not prove exact region topology.

Fine signed mismatches, all extra components or counters:
- DejaVu Sans Mono: a (extra component); k, w (extra counter).
- Liberation Mono: Q, f, o (extra component); a, d (extra counter).
- Noto Sans Mono: 8, B, X, k, t (extra component); A, W (extra counter).

Both skeleton mismatches are DejaVu Sans Mono lowercase i (14/raw, 14/minimized), target (2 components, 0 holes), replay (1,0), IoU .957447 and .52 respectively. Direct mesh versus overlay provenance not established. The old area-parity tolerance does not certify topology. Follow [Phase223 isolation protocol](../../../GEOMETRY_ACCESS_AUDIT_PROTOCOL.md). No autonomous discovery, automatic selection, formal synthesis or recognition claim.

[DejaVu reference/replay](dejavu-sans-mono-reference-replay.png) · [Liberation reference/replay](liberation-mono-reference-replay.png) · [Noto reference/replay](noto-sans-mono-reference-replay.png).
