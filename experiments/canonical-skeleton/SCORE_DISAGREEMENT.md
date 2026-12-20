# D2. Locate the D1 disagreement and test the scope of its rule

**Frozen diagnostic, 20 December 2026.** [Failed D1](results/joint-response/response-audit-20261220-01/REPORT.md) · [All original views](results/joint-response/response-audit-20261220-01/GALLERY.md) · [Code](score_disagreement.py) · [Tests](test_score_disagreement.py) · [Architecture](ARCHITECTURE_REVIEW.md#architecture-check-20-december-2026)

## Decisions and limits

Which recorded comparison first violates D1's numerical contract? Is the failure a large residual, a change of side at .74, or both? Is the discrepancy present at the same transform, introduced by maximizing, or confined to overlap with another measurement? The archived one-line error cannot distinguish these. A separate logical question is whether D1's requirement for repeated improvement can reject a complete repair on a previously clean subset. Test that without using any glyph outcomes.

Reuse only the [immutable D1 archive](https://github.com/Kommynct/orthography/commit/b335d2728ebc6bc94a8fe1625f97eb8f2bad93ef), its pinned C3 and earlier terminal inputs and the unchanged scorers. Verify the original request, manifest and shape of every input. D1 is failed. No estimate from D2 revises it. No optimizer, search, new geometry, rerendering, threshold change, production decision or historical transaction. Scores on the same masks cannot validate extraction. Separate relations from comparison failures. No protected inputs.

## Five comparison tables

Every entry is identified by the original group ordinal and row number in D1's [index](results/joint-response/response-audit-20261220-01/index.json). Keep the primary table in full precision as stored. Absolute discrepancy above 1e−6 or different strict >.74 flags is a mismatch. Require finite values and complete keys. Compare 12 groups × 6 pairs × (1 axis + 6 × 33²) = 470,520 rows to each of two references. Use noncontiguous offset projections for the remaining comparisons.

| Other score | Compared with D1 primary | Rows |
|---|---|---:|
| Independent float64 peak, either direction | All | 470,520 |
| Independent value of the saved directional winner | All | 470,520 |
| Before restart | First five on each side, all groups | 10,872 |
| C3, eight selected groups | First nine on each side | 23,376 |
| Terminal, four groups | First thirteen on each side | 24,360 |

These 999,648 comparisons overlap. Report error maxima, counts above tolerance, flag changes, intersection, union, and every offending index in disagreements.npz. Reconstruct first failed call in D1 order, dense then saved winner globally in pair-major order, followed by archived and initial values per group. The repeated per-group dense check is redundant. Ties for sample selection use group then row, with original pair-major order for the first global failure. If all comparisons agree, record an unexplained failure and audit execution provenance. Never clear D1.

Report separate primary and reference counts and maxima for each disjoint and cumulative placement subset, all 16 sets of newly failing and repaired rows, the archived guards and missed relationships. These are for locating discrepancies only. Withhold all transactions. Never use a more favorable table to decide a repair.

## Bounded numerical attribution

Take the union of each table's first mismatch, largest absolute over-tolerance residual, largest absolute flag-changing residual and the two primary scores nearest the boundary, one per side globally. At most 17 unique rows. Rebuild axis points from archived state or visible points from saved masks. For both directions and every one of 1,200 transforms compute (a) original float32 fields with products and sums in float64 and (b) the independent float64 path. Keep the saved witness fixed as well as both new maxima. Save zero-based keys, transform, scores and exact field overlays. The [primary field](visible_skeleton.py) filters float32 buffers. [SciPy 1.17](https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.ndimage.gaussian_filter.html#notes) stores intermediate arrays in the output type. [NumPy 2.3](https://numpy.org/doc/2.3/reference/generated/numpy.matmul.html#notes) may use optimized matrix multiplication. These are reasons to test precision and reduction separately. The cause remains open.

Let P be the original primary peak, M the mixed precision replay at its winner, F the independent replay at that winner, W the archived independent winner value, and D the archived independent peak. Record P−M, M−F, F−W and W−D in this order. Require the sum to match P−D within 1e−12. Report the recomputed independent peak minus D. A fixed-winner replay residual or independent peak residual above 1e−12 leaves attribution unresolved. Otherwise inspect which terms cross .74 and how they combine. P−M includes any primary field replay drift as well as product, accumulation and storage. M−F includes field implementation differences. W−D isolates the cost of keeping the primary witness in the reference path. These are arithmetic contrasts, with no exact real-valued oracle.

## Decision controls

Use five complete synthetic tables of length 39,210. Baseline .5 with one .8 on the first original visible, axis, crossed or two-fresh row, or no violation. Trial .5 everywhere. Identical primary and reference, all guards and retention true. Require the trial to be clear in all cases. Predict that only the original visible case satisfies the unchanged D1 predicate. The axis case lacks visible gain. The crossed and fresh cases lack nine-position gain. The clean tie has no gain. Test the source of rejection separately from any visual interpretation. No alternative admissions.

An independent reduction in the workflow reconstructs keys and row projections without importing the audit. Require matching mismatch sets, counts, direction, transform, sampled scores, paired turnover and synthetic outcomes. Verify candidate paths against the saved exports only in a later prospective transfer test if justified. Reject missing, nonfinite, malformed or unverified records. Archive failures.

## Resources and next decision

One new public GitHub-hosted Ubuntu 24.04 x64 CPU attempt. Existing pinned checkout, CPython 3.13.5 and hash-locked runtime. Source is the sole parent of the explicit request. Preflight verifies pinned archive manifests and code. No random seed or new packages. Ten minutes for the job, 180 seconds for diagnosis, 64 MiB and 1,000 files. Record elapsed seconds, peak RSS, selected row replays, dot products, zero new optical observations and independent verification time. Counts exclude tests. At most 81,600 directional transform scores. No automatic retry.

- A mismatch confined to historical or restart values requires identical-input and batch comparison before modifying scoring. A replay residual points first to field inputs, direction or indexing.
- A stable fixed-winner discrepancy requires separating field arithmetic from reduction on a disjoint numerical control. A winner gap requires directional and tie checks under the same precision. Report mixed and unavailable cases. No epsilon widening or rounding to a pass.
- Preserve the scope controls as a regression for interpreting transfer. Do not generalize D1's replicated-gain rule to general endpoint feasibility. No state change until every mandatory check agrees. Close the placement question with verified measurements before blinded tests on disjoint geometry. No more tuning on the two exposed families.
