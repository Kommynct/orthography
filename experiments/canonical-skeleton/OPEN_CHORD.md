# D14. Open a chord and keep the projecting stroke

27 December 2026 · [D13](results/joint-response/response-audit-20261227-09/REPORT.md) · [Programs](chord_repair.py) · [Observations](chord_observations.py) · [Verifier](verify_chord_repair.py) · [Tests](test_chord_repair.py)

D13 cleared the edited comparisons but the fork and projecting cycle collided on four placements. D10's straight interval matched two different closed forms. Put the projecting cycle into the edit and open a single broad cavity around part of an interval. Keep the other part as a stem. Predict a starting collision with the bridge, a passing oval comparison and separation from the fork at the endpoint. The interval can lose its incidence, the vacancy can vanish, the stem can resemble the fork under unequal scaling or an unchanged rival pair can fail. Measure each exclusion independently.

## New supplied opportunity

One joint endpoint in cell 24 at advance 22, precision 1e−9. Coordinates are binding. Use [ordered quarters](OPPOSED_COUNTERS.md#definition) and the original observer. No random starts, earlier programs, replacement options, proposer, tuning or data split. Retire both groups.

- Slot 0 has poles (12.9375,12), (9.1875,8.625), (6,12), (9.5625,15.375) and handle lengths (1.9375,1.875). Radii in that order are 1.0625, 1.125, 1.1875 and 1.125. Join the first pole to (18.1875,12) with radius .96875 at the tip.
- Slot 1 joins (12,12) to (12,5.625), (6.5625,15.1875) and (17.4375,15.1875). Radius 1.125.
- Slot 2 has opposed cycles at (8.15625,12) and (15.84375,12), radii (2.4375,2.90625), handles (1.34375,1.625), facing poles connected. Stroke radius .90625.
- Slot 3 has center (12,12), radii (4.125,4.6875), handles (2.3125,2.5625) and stroke radius 1.03125.

One binary command replaces both arcs between the first and third poles with their common chord, giving a straight two-span taper for the start. The forward command opens that span into the upper and lower arcs. Both poles, the three original radii and the right span are fixed. The two paths form a single atomic intervention. Verify reloaded inverses against the declared endpoint including exact paths, pixels and all fixed rivals. No success by dropping part of a path or reparameterizing it.

## Evidence and vetoes

1. Require a through interval, then disjoint monotone quadrants and an outward stem. Verify the opening by strict endpoint ordering, [D12](PROJECTING_STEM.md) extremum checks and distinct terminal and cycle counts. Retain the radial, physical, legacy, continuous two-way, exact polygon and PL vetoes.
2. Keep one component per slot, 0,0,2,1 then 1,0,2,1 holes. At both envelope bounds, fine and export, confirm slot 0 topology change, area increase, a positive symmetric difference, the center (9.46875,12) vacated, the upper and lower poles newly present and the extension midpoint (15.5625,12) retained. Ink changes at every placement.
3. Apply the same landmark tests plus root retention at all six stages with the one-unit probe rule. All 198 matched extractions must start with two tips spanning the chord midpoint and stem root, no junctions and no isolate. Require one new returning path through the far pole, one outward tip and one junction at the original root. Verify the fixed ray assignment, bridge, opposite paths and oval as in [D12](PROJECTING_STEM.md).
4. Inherit the [D7 protocol](FORK_REPAIR.md), [precision](FORK_REPAIR_PRECISION.md), [preflight](FORK_REPAIR_PREFLIGHT.md) and [D13 checks](DIVIDE_OPENING.md#survival-and-decision) at parent 96440c66c09ff62aad4b7d1cd02ca700f9637a38. Both groups, 78,420 indexed comparisons including all 33² independent offset combinations per visible channel, 1,200 transforms each direction. Verify both maxima and primary selections in float64 on independent restart within 1e−12 with identical strict >.74 flags. Report ties, turnover, the five and nine subsets and all remaining rows.
5. Require fully eligible and supported states, incident failures and passes, confirmed physical intervention, fixed parity, zero new failures, nonincreasing excess for axes, original nine and remaining rows and overall excess reduction >1e−6 on both calculations. Only protected progress to a feasible endpoint permits isolated replacement under the [transaction rule](STRUCTURAL_IDENTITY_SPACE_ROADMAP.md#3-transaction-requirements-and-proposal-hypotheses). Verify exact bytes and hashes on acceptance or rollback. Review every actual group, offset and witness panel. Stop interpretation on missing or conflicting evidence. A complete repair advances to fresh disjoint coupling. Otherwise identify the first exclusion before testing a different explanation.

One public hosted CPU attempt, request response-audit-20261227-10, mode open-chord. D13 manifest and regression checks first. D7 output and failure schema. Two passes total 528 placements and 1,584 mask pairs. Job ≤20 min, experiment ≤600 s, virtual memory ≤6 GiB per experimental process, archive ≤64 MiB and 1,000 files. No retry or workflow chain.
