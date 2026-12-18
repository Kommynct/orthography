# Structural survival on archived geometry

[Architecture decision](ARCHITECTURE_REVIEW.md#four-shapes-and-36-slots-18-december-2026) · [C1 reversal](results/joint-response/response-audit-20261217-15/REPORT.md) · [Implementation](structural_survival.py) · [Tests](test_structural_survival.py)

## Decision to make

Which distinctions are missing before extraction, lost through terminal pruning, changed by geometric fitting, or lost only when both interact? This is a retrospective attribution test on exposed archives. No new glyphs, subset selection, optimization, parameter search, training or admission. All official checks stay binding. The .74 ceiling applies separately to every row. Removing an operation in a diagnostic intervention does not change eligibility.

## Two comparisons with different denominators

1. [The 36-slot result](results/joint-response/response-audit-20261217-12/alphabet/GALLERY.md). Verify the order, both float64 checks, transforms and offsets of all 306,810 original scores. For each of 58,905 unordered four-slot subsets histogram the number of failing pairs from zero to six. Each pair must appear 561 times. Count axes alone, raw alone, minimized alone, axes with raw, either visible channel, nominal with axes, and the full conjunction. Also count pairs first blocked by adding minimized rows to axes and raw. Retain only aggregates. These are dependent subsets of an existing failure. Zero bad pairs would still leave all other guards to establish. No quartet is selected or reused.
2. [A2](results/joint-response/response-audit-20261217-09/GALLERY.md) P and Q sources, [Phase233 terminal replay](results/joint-response/response-audit-20261217-05/GALLERY.md) S0/S1/T0/T1 and C1's two matched triplets. Use all twelve prespecified groups. Include Q's failed guard. Match nine offsets exactly, retaining the first nine of thirteen for the terminal replay. Report all six unordered pairs and each group's original guard status. The primary pairs for mechanism inspection are A2 (0,1), terminal (2,3) and C1 (0,3), zero based. These are three distinct questions, respectively about flattening a bend, retaining a useful junction and losing a fixed rival. The Phase233 replay tests ID13's context, not the later ID17.

## Reconstruct and intervene

Start from the archived 112 px ink for each slot and offset. Cache by exact dtype and bytes. Recompute the observer, requiring bitwise parity with every saved raw and minimized mask at 14, 18 and 24 px. Use the original filtering, threshold, scale normalization, canonical D4 orientation, thinning, fitting, rejection and fidelity logic. At each size record four masks.

| Index | Mask | Operation |
|---:|---|---|
| 0 | raw | Original thinned skeleton |
| 1 | prune | Original terminal pruning applied to raw at the exact observer-scale cutoff. Verify commutation across all eight orientations on every input |
| 2 | fit | Original fitting and fallback with pruning disabled, raw required unchanged |
| 3 | full | Original minimized result with all defaults, including any fallback |

Check that full agrees with fit wherever pruning changes nothing. Fitting here includes rasterization and fallback, so a pure curve-fit claim would require further isolation. Retain mask bitmaps, actual pruning limits and counts in the order components, cavities under the original rule, isolated pixels, terminal pixels and junction pixels. Junction pixels can cluster. Counts alone cannot certify graph equivalence. Check the [earlier counter-count limitation](results/joint-response/response-audit-20261217-13/REPORT.md).

For each pair and size cross all four masks on the left with all four on the right. Every cell has 81 independent placement combinations, both directions and all 1,200 transforms. Recompute maxima in float64 and verify saved winners to 1e−6 with identical flags. Require parity with archived visible scores at the two official corners. Reuse pinned axis rows. Record dense arrays in order pair, size, left stage, right stage, left offset, right offset. Reverse true means transform the left side onto the right. Save all 279,936 mixed comparisons. The only official rows are the original axes, raw/raw and full/full. Missing masks, degeneracy, incomplete coverage, ambiguous orientation or score disagreement stop inference.

## Predictions and interpretation

- Original rows must reproduce both Phase233 repairs, the A2 source failures and all four C1 reversals. Recheck five-offset, additional, visible and all-row protection with original guards and peak excess reduction greater than 1e−6. The seven contrasts include S0 → S1 as a translation control. No credit from alternative masks.
- For each primary pair at each size report peaks and flag counts on all rows and counts restricted to the exact full/full failures. For each endpoint with the other held raw or full, record per-row failure patterns as four bits in stage order. For example 0101 means the row fails for pruning and full only. Examine C1's 36 new rows first. Holding the bend full, compare raw, prune, fit and full on the bridge. Repeat with the bend raw. A flag present for raw/full and absent for full/raw implicates the bridge on that row. Prune alone sufficient and fit alone insufficient identifies pruning dependence within these interventions. The opposite identifies fitting dependence. Both may suffice, both may be required or the other endpoint may matter. Record mixtures. Flag removal is separate from preservation of structural relationships. Use the same table on A2 to test the bend with the line held fixed. Check stable controls for losses as well as gains.
- If the 36-slot output still fails on axes and raw, observation changes cannot rescue that constructor. If C1 or A2 loses structure during minimization, next require matched evidence distinguishing a genuine persistent relation from a short nuisance at comparable scales. A stable positive and a negative are both required before proposing any measurement change. If the raw view already fails, return to physical support and optical retention. Never choose a per-pair observer or tune on these examples. Even a complete diagnostic reversal cannot qualify human discrimination.

## Budget

One direct-parent, pinned public GitHub-hosted Ubuntu 24.04 x64 CPU job, CPython 3.13.5 and existing lock. Twelve groups, 432 ink requests, at most 864 calls to the three-size observer, 1,296 original views. At most 144 unique masks per group and size, two scoring passes of at most 895,795,200 directed transform evaluations each. No fresh render or reoptimization. Archive shared tests, runtime, peak RSS, work, evidence, original gallery links and paired 14 px images. One 20-minute job with a 980-second replay limit. Archive failures, no retry, no protected inputs, no automatic next step.
