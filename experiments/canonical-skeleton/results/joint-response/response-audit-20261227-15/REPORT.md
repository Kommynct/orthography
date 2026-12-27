# D19. A complete repair behind a flat local response

[Common protocol](../../../GENERATED_OPPORTUNITIES.md) · [Frozen specification and draw](draw.json) · [Source](https://github.com/Kommynct/orthography/commit/3423df43cf88aead3e4f8f8532a8cddd31f9fc18) · [Request](https://github.com/Kommynct/orthography/commit/5d5e5d3e581a12cf6565f04c3bc37568dab8f2a3) · [Run 52052566802](https://github.com/Kommynct/orthography/actions/runs/52052566802) · [Archive](https://github.com/Kommynct/orthography/commit/3ec010add5914045afbec41d3a930bbccfc9f06f) · [Manifest](SHA256SUMS)

**Both opportunities verified on one problem.** The two small physical steps have no observable response on this grid. A larger step changes the observations. The axis edit alone gives the lowest peak and an unusable two-cavity export. Only the combined intervention qualifies.

![All eight groups](controls.png)

[Axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Full gallery](GALLERY.md) · [Rows](index.json) · [Checks and transactions](control.json)

## Results

| Arm | Peak | Excess drop | Changed winners | Direction changes | Result |
|---|---:|---:|---:|---:|---|
| [Base](base-guards.json) | .900252 | — | — | — | Two conflicts |
| [Minus](state-minus.json) | .900252 | 0 | 0 | 0 | Roll back |
| [Plus](state-plus.json) | .900252 | 0 | 0 | 0 | Roll back |
| [Direct split](state-split.json) | .900252 | 0 | 2 | 0 | Retain parent |
| [Wide](state-wide.json) | .899454 | .000798 | 8,266 | 0 | Progress only |
| [Boundary](state-boundary.json) | .899291 | .000961 | 4,802 | 0 | Progress only |
| [Graph](state-graph.json) | .728207 | .160252 | 19,605 | 14,986 | Roll back, invalid |
| [Joint](state-joint.json) | .732052 | .160252 | 19,605 | 19,588 | Replace |

The first six arms have the same 13,070 failures against 1 and 3. Two axes, 300/900 visible at five, 972/2,916 at nine, 12,096/36,288 additional. The last two clear all of these. All seven changes preserve the 6,535 at-risk passes against 2 and 19,605 fixed passes with zero fixed drift. The wide step worsens total excess from 1,103.09 to 1,111.55 despite reducing the peak. Boundary brings the passing pair to .736097. Neither clears a single failure.

The ±2⁻²⁸ steps each change support by over 5.5e−8 square units at both envelopes, fine and export. Every pixel, extraction, directional maximum, winning index and tie count agrees. The larger radius step changes all 33 ink placements and mask stacks at each size. Direct subdivision changes no pixels or masks yet changes three row scores by up to .025567, including an apparent .000536 axis gain. The exact certificate has zero restriction and length error. Keep the original physical path. This is a two-step local test, with no assertion of a constant neighborhood.

Both signed effects are real at every resolution. Export fill and cut are .43732 and .05064 on the interval, 16.00512 and .09425 on the open graph. The [graph alone](graph-guards.json) has two holes at every physical check, retains the old midpoint, exceeds area at 80.557 and loses support in all 198 extractions. The extra cavity is visibly absent after filtering. The [combined edit](joint-guards.json) changes area 24.965 → 64.646 and symmetric difference 72.118. It has one opening, both extrema and a vacant midpoint through every stage. Axis, nine and additional excess drops are .055645, .160252 and .160002. [Row 13207](repaired-joint.png) falls from .900252 (3→0, phases 4/4, transform 972) to .725078 (0→3, 4/4, 960). The [new peak](witnesses.png) maps 0→3, 4/30, 972 at 14 raw. Inspection of the groups, overlays and offset arrays including the unchanged views found no further veto. All six rollbacks restore the exact start. The isolated replacement is 3ba3d30e8ae47adda5fa9578b6d9d3cce011838051178ed40ae0d678af473ce2.

## Verification and cost

[256 tests](tests.log) passed in 41.807 s on [public hosted attempt 1](provenance.txt), Ubuntu 24.04 X64 image 20261129.29.1, CPython 3.13.5 and locked dependencies. Experiment 308 s. [Primary](primary-cost.json) 128.676 s, 545,920 KiB peak, 39.745 rendering, 50.046 guards, 38.171 scoring. [Restart](restart.json) 166.588 s, 691,400 KiB, 75.095 rendering, 54.421 guards and integrity, 37.071 independent scores. Two passes cover 2,112 placements with 588 exact reuses on primary and 1,524 actual evaluations, 4,572 raw and as many minimized extractions. Each scorer used 6,368 point requests with 5,027 hits and 358,186,800 directed transform scores. [Verification](verification.json) reproduced 313,680 rows, 627,360 directional maxima and selected scores within 1.34e−15, identical flags. [Turnover](turnover.json) includes 90,009 exact ties, 113,764 within 1e−12, no direction ties within tolerance. Geometry, renderer, extraction and guards are shared. These are dependent deterministic stress tests.

## What is now supported

Keep the following error counts separate. Truth here means the specified physical or mathematical intervention, never reader performance.

* The [rational PL controls](../../structural-identity-foundation/structural-identity-foundation-20261215-01/mathematical-controls.json) identify all 32 transformed positives and reject all four negatives. The grid misses nine copies among 28 scoreable positives. Four point cases have no grid result. After transforming ink, [0/24](../../structural-identity-foundation/structural-identity-foundation-20261215-01/summary.json) minimized PL comparisons are exact. [Polygon controls](../../affine-region-exchange/affine-region-exchange-20261214-01/REPORT.md) give eight two-way residuals below 3.27e−8. Keep 2e−6 scoped to their numerical regime. Exact certificates cover noded PL and the proved separations and invariants of the declared curves. Unresolved contacts, poor conditioning and general curved equivalence stay outside positive claims.
* [A2](../response-audit-20261217-09/REPORT.md) routed 8/8 pure splits and retained 16/16 actual edits, zero wrong routes. The eight one-step changes were invisible to the scores. [A3](../response-audit-20261217-10/REPORT.md) found sampling behind two axis crossings and 18 visible crossings at a single placement. [B2](../response-audit-20261217-12/REPORT.md) gave no protected descent on the five nuisance families. Deleting an arc would look successful on its own matched score while breaking 482 passes.
* In B2, location survived all 27 views for opening, closing, severance and relocation. Raw/minimized incidence agrees 27/22, 27/22, 21/21 and 27/15 respectively. These different tasks cannot substitute for one another. [Five apparent losses](../response-audit-20261217-13/REPORT.md) contradict both four-connected counts. Preserve that ambiguity and the legacy veto. Actual 14 px threshold loss remains, with four unscorable views. [D3b](../response-audit-20261220-04/REPORT.md) separates equal rendered ink from the generating axis. [D15](../response-audit-20261227-11/REPORT.md) loses 22 required lower-pole observations despite passing scores. A score-only rule would also admit the graph arm here.
* [D14](../response-audit-20261227-10/REPORT.md) bounds a supported negative with a fixed failing rival. [D16](../response-audit-20261227-12/REPORT.md) retains support with 402 conflicts. [D17](../response-audit-20261227-13/REPORT.md) and [D18](../response-audit-20261227-14/REPORT.md) establish single and coupled repairs. D19 supplies mixed and locally flat cases. Each bound applies to the enumerated commands only.

This closes the bounded measurement and opportunity prerequisites for testing recovery in supported classes. Keep every check on future outputs. Retire these controls. No blinded discovery, construction, reader or formal claim follows.
