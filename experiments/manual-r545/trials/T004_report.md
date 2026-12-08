# T004: shorten t top bar symmetrically

**Recommendation: provisionally accept the base modification with the separately evaluated width-following case rule.** Retain the legacy-bar trial as unfavorable case-layout evidence. Root owns cumulative comparison, acceptance and commit; active SVG was not changed here.

## Intervention and measurements

Parent: frozen R546, SHA256 `a38fb3c6259e27554ab1e29e5110e9307502d2c4bdebe6bad1b04ff79a26ad5a`. Trial base t alone differs from this parent. Its starting t was identical to frozen R545.

Top bar x26..374 becomes50..350:24 units removed from each outer end. Upright remains exactly x169.29459..230.70541; bar y599.971..680.473, baseline, height and center200 remain unchanged. Natural origin0 ->-24 and advance400 ->352 preserve26-unit side bearings. Equal400 advance retains origin0. No global scaling or assignment changes.

| Quantity | R546 | T004 |
|---|---:|---:|
| t ink width, units |348|300|
| t upright width, units |61.41082|61.41082|
| t bar thickness, units |80.502|80.502|
| t height, units |718.472|718.472|
| t area, square units |67192.9568354|63328.8608354|
| Natural advance, units |400|352|
| Equal advance, units |400|400|
| Mean36 natural advance, units |392.9674682082|391.6341348749|

Ink width falls13.7931%, area5.75075%, equal-weight mean natural advance0.3393%. Natural advance saving is48 units per t, or1.333333 units averaged over36 equally weighted identities. No vertical saving. Both top-bar arms remain119.29459 units long beyond the upright, rather than143.29459.

## Visual decision

At18/24px the shorter bar retains a broad two-sided junction. Its top endpoints remain visible in the four14px native phases and in natural runs. Equal-layout controls demonstrate the geometry change separately from natural compactness. No obvious new rival emerged in the all36 boards. t remains distinguished from1 by top bar versus lower bulb, i by bilateral top junction versus lower one-sided foot, r by absent bottom serif and different upper branch, p by straight junction versus arch,6 by absent square counter, and z by centered stem/top bar versus side stem and two arms.

Repeated base t remains segmented at natural26-unit bearings. Inspected balanced mixed strings expose no new local collision or merging. This supports modest width reduction without an observed material base regression. It does not establish human noninferiority, optimal width or reading-speed benefit.

**Unfavorable optical diagnostics retained:** raw clear18 equal-layout t/1 absolute coverage difference falls46.474510 ->43.0px²; t/r84.498039 ->81.023529. Natural t/1 falls97.266670 ->72.698044 and t/r84.498039 ->64.525490, while t/i and t/p increase. The natural results include the explicitly declared-24-unit origin change, demonstrating sensitivity to layout registration. These changes are not human-confusion predictions and were not used as an acceptance score. Full30240 pair rows remain in T004_evaluation/all_pairs.csv.gz; no exact raster duplicates occurred in that finite screen.

## Separate case sensitivity

The isolated trial preserves all legacy case rectangles. For t, centering remains symmetric, but the333.347368-unit bar extends past the300-unit base at both sides. It leaves only9.326316 units to each natural cell edge. Repeated-capital gaps fall66.652632 ->18.652632 units, visibly encouraging overhead grouping.

Separate T004_t_bar_width_following_case.svg applies a generic rule to all26 capital bars: x=xMin+7.32631578947368, width=inkWidth-14.65263157894736, original y/height retained. Base paths are identical to the isolated trial. For capital T this restores66.652632-unit gaps. Inspected18/24px focused sequences show separated marks and preserved base identities. This is a sensitivity fixture for the root capitalization decision, not an independently accepted case mechanism.

## Review and reproduction

Protocol preceded editing: T004_protocol.md. Code: T004_render.py. Exact quantities and input hashes: T004_measurements.json. Frozen parent and both candidate SVGs retained.

Visually inspected complete trial alphabet; all36 neighbor boards at18/24px in both layouts and14px at all four phases in both layouts; focused18/24px and14px sigma.65 pages; native sampling panel including inverse polarity; natural ordered-pair pages1–3; variable-length pages in both layouts. Other generated focus/pair pages are not counted as separately inspected evidence. These are model visual inspections, not independent human responses.

T004_sequences.json copies the exact T002 pair and five-round mixed schedule promised in the protocol. T004_pairs_* and T004_mixed_* render those strings with ample spacing. Generic evaluator outputs additionally contain its standard eight-round mixed schedule and its full diagnostics. A possible opaque-tile overlap in the generic balanced panel was reported to root; that panel is not used for this recommendation. Separate reviewed T004 pair/mixed pages avoid it.

Relevant human-evidence boundaries remain those in baseline/HUMAN_EVIDENCE.md: alphabet-relative structure, feature ownership and task-dependent width effects motivate the checks, while no published source establishes this exact reduction as safe for trained R545 reading. Root must compare the integrated revision against immediate predecessor and R545, particularly after i shortening and capitalization changes.
