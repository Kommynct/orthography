# D1 draft. Verify fixed repairs at disjoint raster placements

**Proposed diagnostic, unexecuted.** [C3](results/joint-response/response-audit-20261218-04/REPORT.md) and [Phase233 terminal replay](results/joint-response/response-audit-20261217-05/REPORT.md) are two exposed control families. This test concerns transfer over placements of the same geometry. It cannot demonstrate transfer to independent geometry. Freeze implementation and tests before the next request.

## Decision

Does a protected change on the nine original offsets retain every passing comparison and every defining relationship when both glyphs can move independently across a full analysis pixel? Is C3's placement sensitivity also present in the earlier terminal repair? Distinguish lost structure, new rival alignments and numerical disagreement. No search, geometry changes, threshold changes or selection. Never feed the observations into another proposal on these controls. No new inventory.

Re-export eight C3 groups (line, fanLine, fanTips, fanBoth with suffixes 0 and 1) and all four earlier groups (S0, S1, T0, T1). Read only the pinned exposed programs as measurement fixtures. No archive geometry may enter synthesis. Compare line to each of the other three, fanLine to fanTips and fanBoth, and fanTips to fanBoth at each placement. Compare S0 → T0, S1 → T1, S0 → S1 and T0 → T1. All 16 transactions start independently.

## Offset design

Keep terminal_placement.PHASES in order. Append the Cartesian product of (−.10,+.10) with itself, then the Cartesian square of (−3,−1,1,3) times (24/112)/8. These last sixteen positions are cell midpoints of a four-by-four stratification of one analysis pixel. The 112-pixel optical analysis is distinct from native display placement. Do not infer continuous robustness from this finite test.

| Disjoint rows | Comparisons per group |
|---|---:|
| Six axes | 6 |
| Initial five offsets, visible | 900 |
| Additional through nine | 2,016 |
| Additional through thirteen | 3,168 |
| Additional through seventeen including corners | 4,320 |
| One fresh side, one earlier side | 19,584 |
| Both sides fresh | 9,216 |

All 33 × 33 offset pairs, six unordered slot pairs, six channels, with six additional axis rows give 39,210 scores per group. Report each partition and the cumulative nine, thirteen, fresh-only plus axes and full sets. For fanTips1 and fanBoth1 separately, compare H offset 14 (−.10,+.10) against the matching H at placement 0 offset 0. Compare ink, all six masks and the nine 14 px minimized slot 1–3 scores with the junction at offsets 0–8. Expect the six known violations to return if raster parity holds. Report any mismatch. Never count this reversal as fresh evidence.

## Implementation checklist

1. Use placement_transfer.py and test_placement_transfer.py. Reuse junction_response.diagonal, refinement_controls.restore and wire, joint_response_controls.export, restart, raster_arrays, guards, index and phase_robust_geometry.phase_descriptions. Verify every archived path, state, pixel and flag. Compare C3 against nine.npz and the terminal replay against full.npz at thirteen offsets. Check both archive manifests. Keep the nine-offset guards. Extend topology profiles and exact PL orbit checks to every observation.
2. Make the phase list in intervention_trace.trace optional with its current default. Retain C3's bend/loop probes, terminal_view with the original incidence check and rival_support.linkage with physical offsets. Report complete terminal, junction, component, hole and isolated pixel counts. For the earlier groups record the sufficient incidence profiles (component, hole, isolated, terminals, junction pixels) of (1,0,0,2,0), (1,1,0,0,0), (1,0,0,3,1) and (1,0,0,2,0) by slot. Report strict probe ambiguity separately, including the known S0 exception. No retroactive reinterpretation of old verdicts.
3. Use unchanged directional_scores on each view. Save only within-group keys (i,k,h,h) in pair-major order, 72 × 6,535 values, transform indices and reverse flags. Generalize subdivision_audit.verify and witness_chart with optional phase count, archive filename and within-group filtering for verification. Keep original defaults and scoring. Verify every winner and recomputed float64 maximum both ways. Require identical flags and absolute error at most 1e−6. Test ordering against the full joint_response_controls.measure on synthetic arrays.
4. Require original guards on both endpoints, complete coverage, no newly failing row and a reduction greater than 1e−6 in peak positive excess over .74 on full and visible rows in both calculations. Record progress on nine and on all 33 positions separately. Require both for protected progress in D1. Distinguish a clean replacement by also requiring zero final violations and complete endpoint support. For this replay only, write canonical joint state and path bytes of the trial on clean replacement, otherwise the original. Verify byte equality, hashes, immutability and re-export after reload. Include tests for a new failure only in crossed rows, a score tie, nonfinite data, missing coverage, lost support, disagreement, successful replacement and rollback.
5. Archive every group including failures, exact charts and witness overlays, initial five plus reloaded 33 positions (1,824 observations and 5,472 masks per kind), 470,520 within-group scores, row changes, source/runtime provenance, time and memory. Retain the public CPU workflow time and archive limits. Inspect the existing workflow, pin changed dependencies and both source archives, then verify the exact parent and issue a fresh request alone. No retry or dispatch on completion.

## Decision after D1

Record positives, negatives, ambiguous cases and newly broken rows. Compare the known reversal, fresh-only and crossed results. If apparent repairs fail, identify the first changed observation and actual rival. If they survive, keep them only as exposed regression controls. Close this placement question before separate, disjoint positive, negative and mixed geometry controls. No further hand adjustments, no new descriptor without an observed ambiguity, no solver or scale advancement on D1 alone.
