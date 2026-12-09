# T009 independent geometry and visual review

## Decision

**Recommend provisional acceptance.** Shortened foot preserves a visibly substantial rightward terminal alongside the unchanged tall arch, inner opening and two stems. Reviewed natural sequences spend the saved width while retaining declared bearings; no material new rival or case-marker failure was observed. Acceptance rests on a bounded intrinsic-width improvement with convincing retained structure at ordinary sizes. It does not establish human noninferiority or improved reading performance.

Parent R553 SHA-256: `e60a3341635e29246117ce71ed77e2f7c9d7bcbe1758b8bfbb83941303274bd2`.

Reviewed candidate SHA-256: `5d88ae4148d7f345f7e80025322f027a7bcc26654475798dfcbaf51a09a6b710`.

[Protocol](PROTOCOL.md) read before comparative inspection. Reviewer proposed the earlier bounded foot hypothesis; root implemented the candidate. This is separate source and rendered-output review, not independent human validation. [Independent audit](INDEPENDENT_AUDIT.json) records exact checks and hashes of inspected images.

## Exact edit and measured tradeoff

Independent path comparison confirms the sole base edit is `H374`→`H344` in `p`. Other 35 base paths remain byte-identical to R553. Mapping, all y bounds, equal advances/origins, natural origins, reference body and pitch remain unchanged. Natural advances change only for `p/P`; generic case changes only `P`'s width. `P` x position, y679 and height100 remain unchanged.

| Measure | R553 | T009 | Interpretation |
|---|---:|---:|---|
| `p` ink width | 348 | 318 | −30 units; no global compression |
| `p/P` natural advance | 400 | 370 | −7.5%; 26-unit bearings retained |
| Foot projection beyond right stem | 100.73684 | 70.73684 | −29.780565%; still exceeds 64.10527-unit stem thickness |
| Foot thickness | 85.6363 | 85.6363 | Unchanged |
| Filled base area | 94683.217560 | 92114.128560 | −2.713352% |
| `P` marker width | 333.347368 | 303.347368 | −8.999621% marker area |
| Balanced mean natural advance | 390.467468 | 389.634135 | −0.213419% from R553 |
| Full62 vertical envelope | 929.7544 | 929.7544 | No vertical saving |

Mean natural advance is now 0.848247% below frozen R545's 392.967468 units. This is an equally weighted inventory result. It is separate from any provisional English specimen width.

Remaining foot projection measures 1.650526 px at 14 px, 2.122105 px at 18 px and 2.829474 px at 24 px per frozen 600-unit reference. Native coverage remains phase-sensitive; these physical projections are not guaranteed counts of opaque pixels.

Natural horizontal ink-projection clearance remains 52 units across all62 combinations within floating-point precision. Natural repeated `P` marker clearance remains 66.652632 units. Equal400 repeated `p` clearance increases 52→82 units. That additional equal-layout whitespace is a control consequence, not evidence of better recognition. Natural-layout review is necessary because it moves following shapes left by the saved 30 units.

## Actual rendered findings

**Primary 18/24 px.** Both [focus18 pages](focus_18_p0.375_0.25_s0_1.png) and [focus24 pages](focus_24_p0.375_0.25_s0_1.png), with their corresponding case pages, retain a clear arch and right foot. Shortening does not narrow the arch opening, alter curvature or thin either stem. No visible endpoint dropout occurs in these scenes. Compared with the parent, the terminal is less prominent; that loss is the specific price paid for width.

**Full-inventory context.** All36 rival sheets were inspected at 18/24 in both equal and natural layouts, with both neighbor orders. Additional all36 sheets at 14 px phase(.5,.5) were inspected. `p/i` retains arch plus two stems versus one upright and oppositely placed foot. `p/n` retains curved arch versus displaced uprights and diagonal bridge. `p/b` preserves tall open arch versus lower closed bowl; `p/q` preserves lower opening versus upper cup and step. `p/u/l/r` remain useful watch pairs: upper versus lower curvature, rectilinear return, and hooked shoulder can share local stem/foot features. No new material merger with these forms was observed. Other inventory members were also inspected; rivals listed here are plausible risks, not measured human nearest neighbors.

**Native 14 px phases.** Both focus pages were opened at (0,0), (.375,.25), (.5,.5) and (.75,.75), in both layouts. The shortened foot remains visible in reviewed p/i/n/b/q/u/l/g/r/t/1/h/4 contexts and p repeats of lengths2/3/5/8. At this scale its endpoint is visibly smaller, and some phases make it a compact ledge rather than the parent's longer bar. The retained arch and opening remain the dominant whole-shape cues. This supports the declared bounded reduction; it does not justify further shortening.

**Case and mixed identifiers.** `pPpP`, `PpPp`, repeated `P`, `iPiP`, `nPnP`, `bPbP`, `qPqP`, `PpPi1pP`, `p0P5P8p9` and `PAP/PZP/PTP/PRP/P3P` preserve detached overline ownership in inspected clear and native14 scenes. `P` marker loses roughly9% of its area, but retains its height and vertical separation. Marker boundaries remain visible in repeated capitals. All-capital rows still form an upper-band texture; this trial does not solve that generic-case limitation.

**Variable-length sequences and controls.** Both balanced mixed sheets preserve segmentation in the inspected rows; natural lines become locally shorter where `p` occurs. [Strong controls](controls_18.png) and their 24 px counterpart include Nimbus Sans Narrow, Roboto Condensed and Source Serif4 opsz20 under the declared body-height normalization. They continue to show conventional capitalization's different spatial organization and strong condensed-Latin width performance. These displays provide context, not equal-performance calibration. Neither the target-enriched sequence nor provisional English mapping supplies a reason to prefer this edit.

**Secondary degradation.** Blur14 sigma.65 focus pages and native sampling sheet were opened. Shorter terminal is less salient under blur, as expected from removing ink; no claim of degradation superiority is made. Stress10 compresses the foot toward a small terminal mass in both versions. Comfortable-size findings remain primary.

## Unfavorable diagnostics and limits

Fixed-registration clear18 equal-layout absolute coverage differences decrease for `i/p` 102.831375→100.521576 px², `p/r` 106.811768→104.501968, `b/p` 117.352943→115.623535, `p/u` 97.764709→97.156860 and slightly for `p/q` 99.407845→99.317650. They increase for `l/p` and `n/p`. These unvalidated diagnostics largely reflect changed endpoint ink and overlap; none is translated into confusion probabilities or used as an acceptance threshold.

Existing sampled foreground-component counts remain equal between parent and trial: one component at all three declared thresholds in clear conditions; blur14 has two components at0.75 coverage in both; stress10 has no pixels reaching0.75 coverage in either. These counts do not measure endpoint recognition. Supplied 1770 render receipts record zero boundary ink; receipt count is not visual-review coverage.

Actual inspected files: 26 PNGs, explicitly listed with hashes in the audit JSON. They include 12 clear focus pages, six all36 sheets, two variable-length sheets, two control sheets, two blur focus pages, complete alphabet and native sampling. All generated pair/triplet schedules were not visually inspected. Display scaling can alter apparent pixel size; saved-raster conditions are declared, viewing angle is uncalibrated.

## Acceptance boundary

Retain this exact 30-unit endpoint change if root's review agrees. Main gain is measured natural width; plausible retained recognition rests on unchanged dominant structure and observed surviving foot/case cues. Remaining uncertainty includes peripheral recognition, positional uncertainty, repeated-arch grouping, individual reader variation and sustained reading. No assignment, English frequency weighting, independent reserve or font work enters this decision. Further foot shortening would require a new hypothesis and review.

![T009 actual complete inventory and specimens](evaluation/complete_alphabet.png)
