# C003 — lowered full overlines

**Decision: DEFER.** Root and experiment reviewer agree. Retain accepted case placement. The candidate produces a visibly closer bar/body relation and a small measured upper-ink reduction, but the complete review supplies no convincing ownership or segmentation gain. The smaller gap also leaves less visible separation in native14 H/Z samples. Marks remain present; this is not a demonstrated case-recognition failure.

## Exact isolated change

Source is frozen `accepted/R554.svg`, SHA-256 `8fdb642b68a144b7236bda4312001ffd3aa9e757e439be9d521be6ff17a6bc17`. Candidate `C003_lowered_overline.svg` has SHA-256 `d079097744d2e79f0ca3bc94effa81531a9d5c2c59f4204266cb551216ed23dc`. Later accepted base revisions are outside this isolated trial.

All26 existing letter-case rectangles move by **y−20 units**. Their x, width, height100 and geometric area remain exact. All36 base paths, base references, mapping, advances, origins, baseline and1120-unit pitch remain exact. Revision/title metadata identify the trial. `data-case-policy="width-following-overline-v1"` remains intact, so the existing width-derivation policy is not disabled. No active or accepted file was edited.

`PROTOCOL.md` preceded candidate construction and results. Its fixed hypothesis was that a closer unchanged mark could improve ownership without C002's area loss. It explicitly required a convincing ordinary-size functional benefit; smaller upper ink alone could not select the candidate. One20-unit translation was tested, without a magnitude sweep.

## Verified measurements

Geometry uses the inherited baseline and600-unit reference body, without fitting or independent registration. Equal400 and provisional natural layouts remain separate.

| Quantity | R554 | C003 | Interpretation |
|---|---:|---:|---|
| True letter bar/body gap, units |74.527–75.500|54.527–55.500|20units less clearance for every letter |
| Full62 vertical ink envelope, units |929.7544|909.7544|−20units, −2.151106% |
| Mean26 marker area, units² |32550.825016825|32550.825016825|Exact geometric area retained |
| Equal-weight36 natural mean advance, units |389.634134875|389.634134875|No horizontal gain |
| Nominal line pitch, units |1120|1120|No pitch gain |
| Required three-line outer ink height, units |2994.8854|2994.8854|Unchanged; first lowercase line sets top |
| Required three-line nominal height, units |3360|3360|Unchanged |

The20-unit envelope change is0.466667/0.600000/0.800000px at14/18/24 body. The required uppercase line alone falls from926.000519 to906.000519units of ink height; its natural advance stays12567.346725units. Lowercase and digit lines remain exact. Vertical translation cannot change advance-based wrapping. The separate actual-pitch block demonstrates why the inventory-envelope reduction does not automatically reduce a document block.

All nine SVG/layout invariants pass. All432 clear-condition base-only native comparisons are identical. The4296 recorded sequence/image frames have zero boundary ink; all15 PNGs decode and were visually inspected, including the complete candidate alphabet.

Measured letter-marker coverage varies from−0.344684% to+0.345876% across clear conditions because translation changes raster phase. Every measured clear marker retains peak coverage1.0. At18px the coverage range is−0.091382% to+0.026109%; at24px differences are below0.000008%. These are sampling measurements, not recognition scores or proof of unchanged case reliability. Unlike C002, this trial does not remove20% of the signal's geometric area.

Synthetic digit probes independently use true-top gaps75/55 and the same height100 and horizontal formula. Their areas remain exact; clear coverage varies−0.346390% to+0.302578%, with peak1.0. They test generic eligibility of all36 shapes. No digit case, mapping or encoding is added.

## Actual visual review

`primary_18.png` and `primary_24.png` retain all26 lower/upper pairs, all62 mixed strings, every repeated capital, identifiers, punctuation, focused risks and required specimens in both layouts. Frozen R545 remains visible as cumulative reference. Bars stay conspicuous at ordinary sizes. Bringing them closer makes some capitals look more compact, but repeated capitals still produce a strong overhead rhythm. The change does not visibly resolve a specific ownership ambiguity.

All936 capital/base combinations were inspected in the six `ownership_18_*` sheets: each cell contains `bUb UbU`, with parent above candidate, in equal400 and natural layouts. No new gross collision or material ordinary-size identity loss was observed. Broad G, neighboring tall bodies, flat/pronged tops and narrow I/T/Z were reviewed explicitly. The complete matrices supply no compelling contrary evidence to the weak gain seen in primary pages. This visual audit is not a validated full-report human task.

Both14px phase pages were inspected, covering phases(0,0),(.375,.25),(.5,.5),(.75,.75). All clear case cues remain visible. H and Z lose conspicuous white gap margin in the closer construction, particularly in the half/three-quarter-phase examples. The same reduced separation is apparent in `case_sampling.png`, whose enlargements copy native pixels rather than rerendering at higher resolution. Supplementary sigma.65 rows make the closer bar/body relation less clean. Neither these observations nor preserved peak coverage establish a human error rate. No solid merger or ordinary-size recognition failure is claimed.

The synthetic digit marks remain visibly distinct in the declared rows, including narrow1 and high7/8. Punctuation fixtures show no new obvious collision. `stacked_required.png` retains actual1120 pitch and confirms unchanged outer block height.

## Strong controls and transfer limits

Both Latin pages were inspected with actual outlines/advances: Nimbus Sans Narrow, Roboto Condensed, Liberation Sans/Serif and Source Serif4 weight400 at optical sizes8/12/20. Matching median26 versus median36 materially changes the physical comparison; both are retained. At18px, C003's full62 ink height is27.292632px in both conditions. Nimbus is28.032547/24.434043px and Roboto28.863691/24.317073px for median26/36. Thus the small reduction does not establish a general footprint advantage over strong condensed controls. Their conventional uppercase cues remain visibly different; the pages do not establish equal reading performance.

Existing case evidence is reused, including [Arditi and Cho2007](https://pmc.ncbi.nlm.nih.gov/articles/PMC2016788/) and [Kinoshita et al.2021](https://cris.maastrichtuniversity.nl/en/publications/letter-identity-and-visual-similarity-in-the-processing-of-diacri/), with transfer limits recorded in `case/SOURCES.json`. Neither supplies an optimal R545 mark gap. Ownership, case accuracy, base-identity preservation, sustained reading and reader variation remain unmeasured human outcomes.

## Case stopping assessment and reproduction

The accumulated case screen covers inherited and common-height bars, short bars, dots, bridges, vertical scaling, width-following bars, isolated thinning(C002) and isolated downward translation(C003). C001 supplied a concrete horizontal ownership repair. C002/C003 expose the difference between ink-area loss and clearance loss; neither supplies a convincing next improvement. Other placements and weight cues remain untested proposals, not rejected classes.

No specific further bar edit is supported by the current rendered evidence. Generic case remains provisional. A clearer geometric ownership defect, or evidence separating missed case, false case, misattribution and base identity under mixed-length sequences, could justify reopening it. This stopping point does not certify the present mechanism optimal or the inventory mature.

From the manual experiment root: `python trials/C003/build_and_review.py`. Existing external fonts and shared tools are required; no dependency install or font production is performed. `summary.json` holds readable measurements; `metrics.json` retains per-condition coverage, source hashes and render receipts. `REVIEW.json` records inspected outputs, adverse observations and the defer decision. All candidate, source references and unfavorable images remain available.
