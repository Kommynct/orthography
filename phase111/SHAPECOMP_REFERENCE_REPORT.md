# Phase 111 — ShapeComp reference reproduction and rival audit

## Sources and provenance

- Original paper: Morgenstern et al., ShapeComp, PLOS Computational Biology (2021), https://doi.org/10.1371/journal.pcbi.1008981.
- Selective acquisition: [run 47706435586-1](https://github.com/Kommynct/orthography/blob/results/47706435586-1/results/index.json), dispatch 6b01b69619bc833b3153904ba7fdcdee6d60aa70. All four requested acquisitions succeeded. Original model metadata and published comparison/rating data obtained; H5 was read and verified but not retained because redistribution terms were not established. Original H5 SHA-256: 035f655b5c9af13b32f889f21c86b27aa6f671fa6238c4d3a9319b85a355a843. JSON SHA-256: c8909d23c15f580243cbbbeb5f579a90184162a6fac70127ba63fc2a017f6c88.
- Original 1000 comparison contours (384×2) correspond to stored full ShapeComp and network coordinates. The reference SC array has 40 columns, approximator arrays 22. Reproduced Figure8.m's pdist(SC), not a truncation substituted for it.
- Protocol: SHAPECOMP_REPRODUCTION_PROTOCOL.md, 606c1cd4b9bc46a76feac7757d7cc50e0d11c0b2. Disjoint-set protocol: SHAPECOMP_SET_SIZE_PROTOCOL.md, cffddedf913710082496d668ac54a5f3e4ac10c0.
- Scripts: shapecomp_reference_audit.py (0d419b9a6fd43acecc0f4c381bbde33e8e8f2201), shapecomp_set_audit.py (cfda0785a9ccd15b34bc9a56dd20110c01629675). Local NumPy 2.3.5, SciPy 1.17.0; OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1. Both scripts take original selective-reference artifact ZIP as input, output JSON.
- Exact evidence: shapecomp-audit-evidence.zip, commit dda65c45e7c0916a6fe54fdbdeb5975d439d2e3d, 154677 bytes, SHA-256 e36de3841ac745da22e3e91e54e45da59c0b550e1516db6b2ebb7cb5792f3210. Full per-identity and group rows, 250 pair rating aggregates and exact scripts.

## Results

All 499500 distinct pairs; no nearest-distance ties or zero nearest distances.

| Network | Pearson distance correlation | Spearman | Exact nearest rival | Reference nearest in predicted top five |
|---|---:|---:|---:|---:|
| MatNet | .928 | .9233 | .309 | .658 |
| KerNet1 | .945 | .9425 | .351 | .734 |
| KerNet2 | .910 | .9040 | .250 | .588 |

KerNet2's predicted nearest rival had reference-distance ratio p95 1.64691, max 2.95218 relative to reference nearest. Worst query zero-based 105, actual nearest 871, predicted 439 (reference rank 400); actual distance .521668, predicted rival's reference distance 1.540056. Full reference distances vs first 22 dimensions correlate .99214; approximator Pearson correlations with truncated reference .93716, .95273, .92226 respectively. These are similarity ranks, not measured human confusion rates.

Figure 5B: original stored 250 pair distances and 14 observers' ratings. Mean normalized rating correlation Pearson -.904014, Spearman -.910783 (similarity ratings decrease with distance). Distances equal Euclidean distance between stored 22D coordinates within 8.88e-16. Leave-one-observer-out mean Pearson .762516.

## Set-size sensitivity

PCG64 111036: 27 disjoint 36-shape sets, 972 shapes, 28 unused. PCG64 111010: 100 disjoint 10-shape sets. No optimization or selection of sets based on outputs.

| Network | 36: exact nearest | 36: reference nearest in predicted top five | 36: distance ratio p95 | 10: exact nearest |
|---|---:|---:|---:|---:|
| MatNet | .58230 | .95473 | 1.25849 | .714 |
| KerNet1 | .60700 | .96708 | 1.25617 | .744 |
| KerNet2 | .52984 | .93621 | 1.33224 | .693 |

KerNet2 36-set exact match ranges .38889–.69444 by group; worst ratio 1.98507, query 636, actual 420, predicted 182 (reference rank 24/35). Model approximation error remains material at our intended inventory size. High global correlation alone cannot justify optimizing worst-case rivals with these approximators as sole objectives. Reference ShapeComp itself is not an independently validated reading observer.

## Implementation and limitations

Original preprocessing source selects one boundary from bwboundaries, centers a polygon, resamples, rasterizes inpolygon onto 40×40, flips vertically, predicts. Single filled contour can discard holes and disconnected components; this is a source-code finding, not yet an empirical topology test. Original Keras 2.1.2 sequential network uses 3x3 same convolutions 16/32/64 channels, pooling, channels-last flatten, dense 128, inference-inactive dropout, dense 22. Fresh inference has not been run. Direct raster input would be out-of-distribution until validated. Huang/Baker source files acquired and fingerprinted, but not retained pending license review; no data analyses for those studies yet.

## Next step

Use the exact original contours and published coordinates to reproduce fresh KerNet2 inference with verified original weight bytes, without redistributing weights absent permission. Verify exact preprocessing and numerical parity, then test native-rendered counter/disconnected/junction controls and independent unfamiliar-shape human data. Keep physical letter observer and crowding observer distinct from holistic similarity. Preserve failed fixtures. Both observer and solver gates remain blocked; no synthesis.
