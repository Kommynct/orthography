# Independent review of registered-path evidence

The new implementation addresses the demonstrated provenance defects without treating missing correspondence as visual separation. Its retained and observed channels must remain separate diagnostics.

## Registration checks

`path_registration_review.py` independently examined nine raster fixtures and **31,912 retained paths**. It verified:

- Node assignment is injective, and established current-edge mappings never reuse an original edge.
- Each retained path has a simple, coherent original-node walk whose edges equal its reported original support.
- Matched original length equals the sum of unique source-edge lengths. Supported length is bounded by both source length and observed current length; reported mass uses the fixed original total.
- A path crossing any unregistered edge cannot be labeled retained.
- Returned pair scores reconstruct from their stated kernel and masses; four reversed pair cases have zero symmetry error.

The disconnected-dot pair now returns **retained score `None`, observed score `1`**. This is the intended distinction: no registered original path exists, but blur-born similarity remains observed. Parallel and collinear mergers likewise retain their raw observations while withholding original-path claims. The connected C-closure fixture rejects the new closing bridge even though ink-component lineage remains one-to-one. Stable bar and bent-path fixtures retain original evidence at the first three scales. A solid disk receives no invented original-path support.

These checks establish conserved, inspectable witnesses on these fixtures. They do not establish that every valid correspondence is found. Original stroke-support disks, discrete medial graphs, shortest routes and minimum-cost assignment remain modeling choices.

## Exact pruning checks

The pair implementation prunes only candidates whose mass bound cannot exceed the current best score, using the fact that its kernel is at most one. `test_path_pruning.py` compares the optimized result against full candidate matrices.

All **28 comparisons** matched exactly across seven pairs, two directions and two channels. Cases include a self-pair with equal maximum scores, missing retained evidence, stable/merged geometric fixtures, rejected Phase95 `j/x` and `4/7`, and rejected Phase99 `a/o`. Maximum pruning error was **zero**. Both current and original physical coordinate paths were checked against the selected descriptor records, and each winning kernel and score was reconstructed independently.

## Remaining behavior requiring care

Registration is still discrete. On the stable bend, maximum retained original mass across scales is approximately **`[1, .974, .505, .787]`**. Removing the old five-pixel eligibility cutoff does not make skeleton extraction, matching or maximum-witness selection differentiable or monotone.

Original-length normalization also is not a complete similarity criterion. `path_dilution_audit.py` adds six one-pixel lines above a robust bar. Total original medial length rises from **27.7071 to 204.7071 physical units**. At all three nonzero blur scales, the two thresholded masks are identical, but retained pair score is only **0.379616**. Observed pair score remains **1**. The grayscale blurred arrays differ, so this is not a claim of perceptual identity. It demonstrates why unsupported decorations and original complexity cannot, by themselves, certify visible separability. Full grayscale optical evidence and observed-path evidence must remain independent.

Finally, a high mean of independently maximized pair scores denotes a dense confusion graph. It does not prove that every member shares one jointly registered path, transform or blur condition. The constructive three-path example in `path_counterexamples.md` preserves this distinction without weakening existing family constraints.

## Evidence

- `path_registration_review.json`: provenance and conservation checks.
- `path_pruning_validation.json`: exact optimized/brute-force parity.
- `path_dilution_audit.json`: original-length dilution with preserved observed evidence.
- `path_counterexamples.json`: historical-anchor failures and incompatible family witnesses.

No production threshold, old observer, historical source or alphabet was changed by this independent review. No perceptual calibration or release qualification is claimed.
