# R2. One blind recovery with coordinated path changes

[Protocol](https://github.com/Kommynct/orthography/blob/bf7afda8de63883e1aef0bdda9ea5a0377de6dfc/experiments/canonical-skeleton/PATH_RECOVERY.md) · [Specification](https://github.com/Kommynct/orthography/blob/bf7afda8de63883e1aef0bdda9ea5a0377de6dfc/experiments/canonical-skeleton/opportunity_spec.json) · [Source](https://github.com/Kommynct/orthography/commit/bf7afda8de63883e1aef0bdda9ea5a0377de6dfc) · [Request](https://github.com/Kommynct/orthography/commit/984cbabc1ecd6f153924ed616aff9703cd14c645) · [Run 52058550718](https://github.com/Kommynct/orthography/actions/runs/52058550718) · [Archive](https://github.com/Kommynct/orthography/commit/b43bbf64340b4ca75ecb5ec9e44ef13699d58654) · [Manifest](SHA256SUMS)

**Accept one bounded recovery.** Starting with the same signed interval and three rivals, the coordinated method removed all 13,070 failures and protected every pass. Its verified endpoint differs from the supplied answer. The fixed-turn submission made protected progress, left 40 failures and rolled back. Both methods knew which kind of intervention to make. The label “coupled” here refers to changes across spans of **one** identity. Joint selection of identities remains open.

![Initial state above the withheld answer](reference/controls.png)

![Initial state, rejected fixed-turn submission and accepted coordinated submission](trials/controls.png)

[Reference](reference/GALLERY.md) · [Fixed construction probes](fixed/GALLERY.md) · [Coordinated probes](coupled/GALLERY.md) · [Trial axes, placements, extractions, pair witnesses and overlays](trials/GALLERY.md)

## What changed

| State | Axis peak | Nine-offset peak including axes | Full peak | Failures | Action |
|---|---:|---:|---:|---:|---|
| Start | .795601 | .874124 | .901816 | 13,070 | Needs repair |
| Withheld answer | .638014 | .732223 | .732501 | 0 | Reference eligible |
| Fixed | .679977 | .741006 | .743380 | 40 | Roll back |
| Coordinated | .638014 | .696993 | .711518 | 0 | Replace in isolation |

[Reference transaction](reference/control.json) · [Trial transactions](trials/control.json) · [Full verification](verification.json)

The interval failed all 6,535 rows with each of two rivals. Its remaining 6,535 comparisons all passed. All three changes kept these passes, introduced no failures, and left the 19,605 fixed rows unchanged. Fixed cleared 13,030, including both axis failures, with 12 original and 28 additional visible failures left on pair 0–1. Overall excess fell by .158436391350856 on both calculations. Coordinated and the reference reduced excess to zero, a drop of .161816235979565. Each family was protected. Both signed layers had actual effects at the bounds, fine and exported regions. The anchors and radii survived the change to one cycle. All prescribed support switches, topology, exact supported invariants, continuous registration in both directions, physical and legacy checks held. No unresolved cases or lost views. [Reference restart](reference/restart.json) · [Trial restart](trials/restart.json)

The [original peak](trials/repaired-coupled.png), row 142, changed from .901816 to .725302 fixed and .697685 coordinated. The [new fixed peak](trials/pair-0-1.png) was raw 14 px, 0→1, placements 32 and 3, transform 996. The [new coordinated peak](trials/pair-0-2.png) switched rival, direction relative to the original worst, channel and placement to minimized 24 px, 0→2, placements 30 and 19, transform 960. The transformed overlays show why clearing one witness is insufficient. All 19,605 incident winners changed on each trial. Direction changes numbered 19,419 and 15,384. [Trial ties](trials/turnover.json) include 23,297 exact directional ties, 34,481 within 1e−12 and nine near ties between directions. [Reference](reference/control.json) counts are 18,329, 25,484 and six.

## Search, ranking and prediction

| Method | First finite rank | Proxy leader and value | Submitted probe and screen | Full forecast | False alarms / misses |
|---|---:|---|---|---:|---:|
| [Fixed](fixed-answer.json) | 4/8 | 46 at .732856 | 0 at .727665 | .757175 | 1,610 / 0 |
| [Coordinated](coupled-answer.json) | 8/8 | 41 at .675797 | 41 at .697986 | .708661 | 0 / 0 |

One alternative beat fixed's proxy leader on the three-position screen. Probe 46 itself screened at .728137. All five passed there. The selected candidate failed broader measurement. No full outcome exists for 46 or the other unsubmitted probes. Poor ranking and limited generation are both still plausible for fixed. None outranked 41 on the complete screen rule. Probe 3 scored .693310 but failed the radial center veto in both guard sets. Three spans of the selected coordinated path reached zero turn. The higher finite rank indicates a richer response on this draw. It establishes neither a differentiable optical response nor a necessary geometric feature.

[Forecast](prediction.json) errors reached .055017 fixed and .073990 coordinated over 19,605 rows per arm. Despite perfect flag classification here, the coordinated prediction changed directional winners on 15,212 rows. Forecast, three-position selection and full verification have different inputs and roles.

## Verification and limits

[262 tests](tests.log) passed in 43.234 s. [Provenance](provenance.txt) and logs agree on the direct request, tree, attempt 1, public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5, locked wheels and fonts. The [commitment](commitment.json) and both response hashes match their logged seals and the 134 manifest entries. The isolated workers received [starting data](inputs.json) only. Both filters and exact replays passed. The [starting reduction](starting-parity.json) including transforms, directions, choices and ties was byte-identical across hidden and trial batches. These controls cover the reviewed path. They do not establish universal isolation.

[322 seconds](elapsed-seconds.txt) excluding tests. Search with selection took 6.736 s and 6.836 s before replay, 49 numerical probes and 3,153,600 directed comparisons each. [Reference](reference/measurement.json) and [trial](trials/measurement.json) primary work took 54.209 and 70.254 s, restarts 57.799 and 76.924 s. Peak reported restart memory was 560,292 KiB. The forecast used [17.125 s](prediction-cost.json). Including replays, 1,128 actual renders after 252 exact primary reuses, 3,384 masks per type. No reuse of those renders on restart. Each scorer evaluated 166,592,400 and 245,776,800 directed transform scores in the two batches. Across 196,050 rows all 392,100 directional maxima and selected scores agreed within 2.67e−15 with identical flags. Result bytes equal the original for fixed and each distinct trial for the two verified replacements.

I inspected all five groups, ten construction probes including the veto, generating axes, filled and extracted images, every distinct 33-position panel and the fixed-row and pair overlays. The reference start and trial base have identical audit pixel file hashes. Small thinning irregularities on the interval disappear on minimization. Each new cavity remains legible as a closed chain. The other bodies retain the linked openings, projecting tip and three rays. No additional visual rejection. This is a structural inspection only.

The strongest alternative explanation is a favorable draw and a screen that sent a suboptimal fixed proposal. Coordinate map and directions changed together. A single matched test cannot isolate the cause, establish reliability, or establish any reading effect. Retire every instance and response. Carry the path operator into a disjoint challenge requiring pressure-driven intervention selection, including a previously clear member, with both orders and all five transactions. Require repeated recovery with the resulting method and the remaining Stage 3 transfer and rejection evidence.
