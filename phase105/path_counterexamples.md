# Independent path-provenance counterexamples

These are mathematical and synthetic raster regressions, not proposed glyphs or perceptually calibrated rejection tests. Existing alphabet gates and thresholds remain unchanged. `path_counterexamples.py` saves exact rasters and measurements.

## Scalar length anchoring can invent original support

Two distinct arrays of disconnected disks each have **zero original medial edge length and zero original path features**. One has eight disks of radius 3.2 raster pixels at eight-pixel spacing; the other has six disks of radius 4.2 at ten-pixel spacing. At blur sigma 0.6 in physical units, they merge into long bars with medial paths.

The Phase 102 anchor is `surviving_weight * min(1, current_total / max(original_total, 1e-12))`. With original total zero, the ratio clips to one. The pair consequently returns scores **`[1, 1, 0, 1]`**: raw maximum one, supposedly original-anchored maximum one, unblurred score zero, and maximum over the first three anchored scales one. Its recorded winner assigns `original_mass=[1,1]` at sigma 0.6 even though neither original contains a medial edge.

The blurred pair really does become visually similar; that observed evidence must remain available. The defect is the claim that the matching path survived from original geometry. A correct provenance diagnostic must separate emergent blurred paths from registered original support.

## Original ink coverage alone does not prove medial-path survival

Two close parallel bars have 94 original medial nodes and total medial length **92.8284 pixels**. At physical sigma 0.6, two ink components merge into one medial path of length **41 pixels**, yet **100% of original medial nodes remain covered by thresholded blurred ink**. An original-path query against blurred ink alone would incorrectly certify both branches.

Two collinear bars demonstrate the same issue across a gap. At sigma 1.2 they merge from two components to one, with all original medial nodes still covered. The new connecting segment is not an original continuous path.

Both fixtures require component lineage and geometrically consistent medial registration, not only total length or ink occupancy.

## Component lineage alone also is insufficient

A C-shaped annular stroke starts with one component and no hole. Blur at sigma 0.6 closes its narrow opening, producing one component and one hole. Original medial length changes from **98.3259** to **104.3259 pixels**, while every original medial node remains inside current ink.

The closing bridge is new geometry although component lineage stays one-to-one. Assigning its endpoints to original nodes and taking an original shortest path is insufficient: that route can travel around the entire C rather than along the new bridge. Registration needs route geometry and ordered support. A current path that crosses unsupported edges must not receive a full-curve registered signature merely because other sections have original support.

The fixture collection also includes a stable long bar, stable bent path, solid disk, and a within-component merger. These exercise retained evidence and prevent blanket suppression of paths or connected shapes.

## Dense pair-confusability does not prove one common group motif

Construct three descriptors using equal-length geometric paths: straight X, right-angle Y and three-sided return Z. Identity A contains X and Y; B contains X and Z; C contains Y and Z. Each path has original mass one half.

Every pair has an exact shared-path match, but AB uses X, AC uses Y and BC uses Z. The existing family scan returns mean pair evidence **0.70710677**. Exhaustively requiring one fixed path choice per identity lowers the best joint mean to **0.30368954**, and the best minimum pair evidence to **0.10198093**. There is no single path common to all three.

This is an inference limit, **not justification for weakening the family gate**. Dense pair-confusability remains a valid concern even when each pair is confused for a different reason. Reports must distinguish a dense confusion graph from a coherently registered common motif. The construction is at the geometric-descriptor level; it is not an assertion that a particular historical alphabet family has this structure.

Evidence: `path_counterexamples.json` and `path_counterexample_rasters.npz`.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase105/path_counterexamples.py
```
