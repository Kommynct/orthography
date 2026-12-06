# Phase 110 — observer development (ongoing; no candidate)

## Decision
H110-graph remains ready, observer and solver blocked. Fixed-registration exact toy correspondence works; inherited native ridge filtering is structurally invalid. The new backbone preserves topology on conventional controls, but no approximate coherent route correspondence, control specificity, attenuation, or solver integration has passed yet.

## Exact registered graph oracle
`registered.py` subdivides native embedded edges at all vertex coordinates from either graph without merging distinct coincident vertices. It enumerates injective vertex correspondences at common coordinates and maximizes shared edge length. Missing arcs and degree changes stay directional; no ink or human recognition claim. Fifteen preregistered explicit cases (8 development, 7 holdout) passed in both directions. The separate exact canonical oracle `ci/fixture_contract.py` passed 128 development and 128 source-disjoint holdout cases (seeds 110001, 110002; 32 families each). These are structural invariance tests only, not blinded human confusion labels. A 0.0001-length offshoot remains unmatched (fraction 7.322276854188325e-6). A crossing of disconnected paths cannot explain four connected ports (both directions residual 0.5). Absent graphs explicitly unavailable. Exact enumeration is bounded; near-coincident geometry and isolated-point components need separate tests.

## Native extractor failure and repair
`native_stability.py` tested 108 conventional outlines with original Phase 107 extractor, both with and without ridge filtering. Shape component count and enclosed-counter count are necessary invariants for a faithful spine.

| spacing / transform | filtered failures | unfiltered failures |
|---|---:|---:|
| .175 | 1 | 0 |
| .35 | 1 | 0 |
| .7 | 53 | 0 |
| .35, rotated 37 degrees | 1 | 0 |

At fine spacing the failed glyph is Liberation Mono 1. The clearance/opposing-contact filter deletes essential internal edges, not just spurious leaves. Unfiltered native extraction is only a necessary topology repair, not an observer pass. Initial audit script hit an array constructor bug; corrected before valid run. Expensive repeated line-union buffering then exceeded 180 seconds; replaced with topology-first audit and certified directional distance intervals instead of rerunning the expensive calculation.

`native_backbone.py` keeps raw unfiltered graph, original native regions, and clearance bounds. Only pendant edges whose entire clearance is conservatively below the development view threshold are removed, with one protected vertex per original component. It never contracts unrelated nodes, loses cycles, or treats removed paths as absent native ink. `test_backbone.py` independently recomputes graph component and cycle rank after reduction: all 432 extraction/rotation conditions passed. Conservative midpoint/1-Lipschitz nearest-segment directional arc-length bounds, at .025 outline diameters (not incidence correspondence or acceptance threshold): worst unmatched upper bound 0.01925 (fine vs .35), 0.03375 (coarse vs .35), 0.02806 (37-degree rotation); no absent graphs in these controls. Parallel/perpendicular segment oracles bound analytic answers. Raw lengths, native topology, errors, font hashes, runtime and per-glyph bounds retained. No perceptual threshold chosen.

## Evidence and reproduction
Development only, ChatGPT container, no experiment request/claim or Actions dispatch. Source files transferred byte-for-byte (Git blob SHA verified). Historical source blobs verified: phase107/native_graph.py 2907b84fa12ea18987586d19ea95f80176135ed6; phase107/outline_controls.py a05b52997f8fcca5c1b19ecaff27d429d72a44e3; ci/fixture_contract.py 746c5137823251f4bcc90396db782dfb714071f0. Python 3.13.5, numpy 2.3.5, scipy 1.17.0, Shapely 2.1.2/GEOS 3.13.1, fontTools 4.63.0. Exact archive `development-evidence.zip` SHA256 a65a4a998429df1f9dfbc02acbc3c81cfb8ed89ffa8b402b6ebaa07fe615e017, blob 9f35679c9113c76815a6a4eb8c1fc60f57014e40 contains sources, fixture manifest, original result JSON bytes and SHA256SUMS. Raw timings approximately 0.8s exact fixtures, 5.5s topology, 5.2s backbone. Full runtime parity for new methods not established. No formal acceptance metrics emitted.

```
python phase110/test_registered.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase110/native_stability.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase110/test_backbone.py
```

Next: coherent approximate paths and attachments under fixed registration; independent route oracles and perturbed held-out families. Native similarity specificity and fragile distinctions still unresolved. Do not run synthesis before observer and solver gates.
