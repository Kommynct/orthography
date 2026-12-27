# D13. Can division of a single opening separate two cycles?

27 December 2026 · [D12](results/joint-response/response-audit-20261227-08/REPORT.md) · [Programs](divide_repair.py) · [Preservation](divide_observations.py) · [Restart](verify_divide_repair.py) · [Tests](test_divide_repair.py)

## Prediction and alternative

D12's two-hole rival lost an opening before thinning. All final failures involved that rival. A separate conflict between two single cycles initially affected every 0–3 row. Put the distinction between one and two openings in the intervention itself. Preserve the outer arcs, route their ends inward and join the resulting cycles. Expect the original long opening to match the fixed oval under unequal scaling and to leave initial passes against the fork or projecting loop. A new hole could vanish, the inner junctions could merge, the generated axis could violate center weighting or the split shape could still match the oval. Check every rival even after rejection.

## Exact finite domain

One jointly specified endpoint. Cell 24, advance 22, precision 1e−9. Use the [ordered cubic convention](OPPOSED_COUNTERS.md#definition). All positions and handle lengths in cell units.

| Slot | Endpoint | Radius |
|---|---|---:|
| 0 | Cycles at (8.15625,12) and (15.84375,12), radii (2.34375,3.1875), handles (1.3125,1.75). Bridge from (10.5,12) to (13.5,12) | .90625 |
| 1 | From (12,12) to (18.375,12), (8.8125,6.5625) and (8.8125,17.4375) | 1.03125 |
| 2 | Cycle at (9,12), radii (3.1875,3.375), handles (1.75,1.875). Extend the right pole to (18.375,12) | 1.0625 |
| 3 | Oval at (12,12), radii (4.3125,4.5), handles (2.375,2.5) | 1.0625 |

One binary edit in slot 0. To derive the start remove the bridge and both inner half-cycles. Join corresponding upper and lower endpoints horizontally. To divide the opening replace exactly these rails with the two inward returns and bridge. Every original outer control and radius must remain identical. Verify both routes from serialized bytes, including the exact goal, paths and every unchanged rival. Reindexing is a bookkeeping operation. Only the full physical change can earn progress. No random stream, imported programs, screening, split, proposer or selection after measurement. Retire the examples.

## Survival and decision

- One component per member. Holes 1,0,1,1 then 2,0,1,1. Verify both envelope bounds, fine sweep and export on the changing member for topology, area increase, the center (12,12) changing from empty to occupied and both y = 8.8125 and 15.1875 midpoints at x = 12 changing from occupied to empty. Require positive symmetric difference and changed ink at every placement.
- Retain the two far poles at every stage. Require all three site switches with the existing one-unit probe bound at all six stages in every placement and size. In all 198 paired extractions, require zero terminals, zero then two distinct junctions, one returning path through each corresponding pole and a unique connecting chain. Keep [D7](FORK_REPAIR.md) assignment and [D9](OPPOSED_COUNTERS.md) linkage on fixed members. No allowance for an omitted hole, extra tip or ambiguous attachment.
- Certify the starting path as disjoint monotone outer quadrants and horizontal rails. A genuine straight subarc survives any nonsingular affine map. No quadrant of the fixed oval can contain one. Its axial initial tangent and diagonal chord are not parallel, so its polynomial cannot lie on a line on any interval. Verify incidence, ray dependence, disjoint quadrants and outward spans as before. Retain exact polygon invariants, PL checks, continuous region witnesses, optical, physical and legacy vetoes. The axis proof covers this class only.
- Inherit [D7 precision](FORK_REPAIR_PRECISION.md), [preflight](FORK_REPAIR_PREFLIGHT.md) and the [D12 full audit](PROJECTING_STEM.md#frozen-measurement-and-stop-rule) at parent 724ac6ba2b63f056e971194c52bf09101906fc52. Original observer binding. Both complete 39,210-row tables, all 1,200 transforms each way, all directions and winners independently verified in float64 within 1e−12 with identical strict >.74 flags. Preserve all passes, every family excess and full eligibility and support, requiring both an actual incident failure and an incident pass, confirmed intervention, unchanged rivals and overall excess reduction >1e−6. Apply [the transaction rule](STRUCTURAL_IDENTITY_SPACE_ROADMAP.md#3-transaction-requirements-and-proposal-hypotheses) separately from endpoint feasibility. Check all actual visuals, isolated replacement or exact rollback and independent classification. Inconsistent or incomplete evidence stops interpretation. A verified complete repair leads to disjoint coupling. On rejection identify the first obstruction before another explanation.

One public GitHub-hosted CPU attempt, request response-audit-20261227-09, mode divide-opening. Include D12 manifest and regressions before measurement. Same D7 evidence schema, costs, limits and failure archival. Two passes total 528 placements and 1,584 raw and 1,584 minimized masks. Job ≤20 min, experiment ≤600 s, virtual memory ≤6 GiB per experimental process, archive ≤64 MiB and 1,000 files. No retry or chain.
