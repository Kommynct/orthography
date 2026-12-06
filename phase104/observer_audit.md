# Phase 104 observer audit

## Verified cause and correction

Phase 103 used intersection-over-union (IoU) both to match a blurred hole to an original hole and to decide whether that match was ambiguous. Those are different questions. After two differently sized holes merge, the result can have high IoU with the larger original and low IoU with the smaller original even though it contains almost all of both. The ambiguity test then falsely calls the merged hole a surviving original structure.

The reproducible fixture contains two holes of 816 and 112 raster pixels separated by a one-pixel ink wall. At physical blur sigma 0.6 (raster sigma 1.2), the resulting single hole overlaps 99.51% and 98.21% of the originals. Their IoUs are 0.8620 and 0.1170. The old 0.2 ambiguity cutoff sees only the larger hole. Old registered-cycle counts across scales `[0, .6, 1.2, 2.5]` are `[2, 1, 1, 1]`, falsely retaining the merged cycle at every nonzero scale.

`observer_registration.py` separates match quality from lineage. Candidate matches still need the existing IoU floor. Lineage additionally uses intersection divided by the smaller region area, making substantial absorption visible regardless of relative size. A retained correspondence must have exactly one related original and one related current region. Merges and splits become explicit evidence, never surviving original-cycle claims. The same experimental 0.2 floor is retained, now also used for support; it is not a calibrated perceptual threshold. Corrected fixture counts are `[2, 0, 0, 0]`.

This is a provenance correction. A merged shape can still cause a real optical collision. Existing optical and legacy structural channels remain intact. The corrected registered-cycle observer remains diagnostic and does not qualify any alphabet.

## Validation

`observer_regression.py` checks the unequal-area merge above, the reverse split correspondence, region-order permutation, absent originals, absent observations, an isolated ring, and a ring with an attached spur. Stable ring and spur tracks, cycle lengths, masses, and signatures remain exactly unchanged. No production glyph was designed or generated.

The same audit loads four retained rejected alphabets (Phases 93, 94, 95, 99) and verifies the exact DejaVu Sans Mono, Liberation Mono, and Noto Sans Mono families before rendering controls. All seven banks ran, with 630 unordered pairs per bank: 4,410 pairs, 17,640 channel values. No retained-bank correspondence was affected by this particular merge bug, and every old-versus-corrected channel value was identical. Thus this fix does **not** explain or improve the previously reported ring-pair detection counts. Its effect is established by the targeted causal fixture, not by claiming a gain on those alphabets.

Pair reversal changed a score by at most `1.7881393432617188e-7`, consistent with the existing float32 signature calculations; no material directional error was identified. The original shortest-winding-cycle method remains unchanged and is still not exhaustive on complex graphs. Full original-branch tracking, unmatched-branch significance, and calibrated perceptual similarity remain unresolved.

Detailed lineage matrices, old/new track counts, per-bank pair comparison, and limitations are in `observer_validation.json`. Corrected per-bank matrices are in `observer_matrices.npz`.

## Reproduction and journal

Use the verified environment dependencies listed in the main Phase 104 report. No new observer dependency was added.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase104/observer_regression.py
```

Journal: read Phase 103 registration and Phase 102 path-mass code; isolated the unequal-area IoU ambiguity error using exact raster regions; reproduced it through the full graph/cycle extractor; added separate lineage support; reran causal fixtures and all seven retained diagnostic banks. No Phase 100–103 source, acceptance policy, or alphabet artifact was modified.
