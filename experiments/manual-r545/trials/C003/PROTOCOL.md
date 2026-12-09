# C003: move existing overlines down 20 units

2026-12-08. Written after reading prior C001/C002 decisions and inspecting their actual case sheets plus the current R554 alphabet, and **before candidate editing or comparative results**. Parent `accepted/R554.svg`, SHA-256 `8fdb642b68a144b7236bda4312001ffd3aa9e757e439be9d521be6ff17a6bc17`. Work stays in `trials/C003/`. No active/accepted geometry, base assignment, shared tool, final metrics, Git or upload action changes.

## Concrete hypothesis

Width-following full overlines fixed a prior horizontal ownership defect without constraining naturally narrow bases (C001/R547). C002's 100→80 thickness trial retained the same lower edge, saving 20 units of upper occupied ink while losing 20% marker area; it was deferred because no persuasive ownership or usable-layout benefit emerged. C003 isolates vertical placement instead.

Translate every existing letter-case rectangle by **y−20 units**. Preserve its x, width and height100 exactly. Current true own-body gaps are 74.527–75.500 units because inherited y positions were rounded; candidate gaps become 54.527–55.500 units. Do not replace these inherited positions with fresh yMax rounding. All 36 base paths, uppercase base references, mapping, advances, origins, baselines, space and pitch remain unchanged. No bridge, body reshape, narrower bar, extra spacing or separate uppercase alphabet is introduced.

Hypothesis: bringing the unchanged mark closer to its own base may strengthen local ownership while reducing excess upper occupied space. The full62 envelope should fall by 20 units, or0.467/0.600/0.800px at14/18/24 per frozen600 body. This is not an advance or nominal-pitch saving. The required lower/upper/digit block may retain exactly the same outer ink extent because its first lowercase line determines the top.

## Evidence and risks

Reuse `case/REPORT.md`, C001 and C002 records, `case/SOURCES.json` and `protocol/EVIDENCE.md`. Conventional-case experiments and added/omitted-feature priming do not test this generic mechanism or supply an optimal gap. Full-report feature-contingency research motivates inspecting ownership and base identity together; closer grouping is not universally better. No fresh broad literature search, reserve access or human-observer claim is justified.

Reduced gap could visually attach the bar to a top stroke, close a feature, increase roof density, or make a neighboring ascender seem to own it. Risks include flat or multi-pronged tops H/O/Q/E/L/Z, narrow I/T/Z, broader G, and ordinary A/B/G/I/T/P neighbors. Equal400 G already has a geometric overhang; a lowered G bar may approach a tall neighboring body more closely even when the natural layout remains clear. All 36 neighbor identities receive equal coverage. Scalar bounding boxes, coverage or component counts cannot establish reading quality.

Marker geometric area remains exactly constant, but raster coverage can vary after a fractional-pixel translation. A connected-looking raster under one phase does not itself establish human confusion; conversely, an unchanged integrated ink total does not establish reliable ownership. These are distinct from C002's thickness/area loss.

## Predeclared rendering schedule

All candidate/parent comparisons use actual editable SVG paths/rectangles, the existing direct vector coverage renderer and fixed600 reference. Shared origins, fractional phases, baselines and declared advances remain. Equal400 and natural layouts are always retained. Figure row spacing is presentation spacing; a separate stacked specimen uses the actual1120-unit pitch. No glyph fitting or independent registration occurs.

1. Primary18 and24px at phase(.375,.25): every letter lower/upper pair; all26 repeated capitals; deterministic mixed all62 strings; required three-line specimen; mixed identifiers and the existing Noto punctuation fixture. Frozen R545 appears separately in the ordinary pair and required-specimen comparisons as the cumulative reference.
2. Full ownership matrix at18px, phase(.375,.25): for each uppercase U among26 and each neutral base b among36, render `bUb UbU`. These two triplets cover case in the middle and on the flanks. All936 combinations, both layouts, parent and candidate. Three fixed12-neighbor column groups keep native pixels inspectable. Their known slots support visual audit only, not retrieval or confusion scores.
3. Primary24px targeted ownership strings cover broad G, narrow I/T/Z, flat/pronged H/O/Q/E/L, tall A/B neighbors, repeated case and mixed lengths. These supplement the complete18px matrix rather than claiming exhaustive24px combination testing.
4. Native14px at phases(0,0),(.375,.25),(.5,.5),(.75,.75): all26 lower/upper pairs plus predeclared ownership-risk strings, identifiers and generic digit probes. Supplementary14px sigma.65 rows use the same selected strings; they cannot override comfortable18/24px findings. No extreme-degradation selection.
5. Generic eligibility probes mark the ten digit-labeled bases separately with the accepted horizontal formula, height100 and true-top gaps75/55. These are synthetic geometric fixtures, not digit case, encoding changes or assignment changes. Keep their exact true-top construction separate from inherited rounded letter positions.
6. Strong Latin controls: Nimbus Sans Narrow, Roboto Condensed, Liberation Sans/Serif and Source Serif4 weight400 optical sizes8/12/20, with the same case/identifier specimens at18px under both median26/36 normalization. Their original outlines and advances remain. Existing broader R554 comparator evidence remains available; no equal-reading-performance inference follows.

Fixed focused strings, selected from baseline geometry before candidate construction: `aGa bGb iGi tGt 8G8 GgG`; `aHa bHb hAh hBh hGh`; `aOa aQa oAo qAq oGo qGq`; `eAe rBr lGl zGz pGp`; `aIa aTa aZa iAi tBt zGz`. All appear at18/24px. The first, second and fifth recur at all14px phases together with punctuation fixtures `IO0l iI1l Aa. aA, a'A` and `a-A a_A (aA) [Aa]`. Mixed identifiers also include `aB7dE F2gH3i jkL9 mNoP6qR`. Nearest-neighbor pixel enlargements of H/I/O/Q/G/Z supplement native-size pages without supplying additional rendering resolution.

## Measurements and review

Verify every permitted and forbidden difference directly from SVG: only26 rectangle y values change, each by−20; all bases, references, other rectangle attributes, layout and mapping match. Native base36 arrays must remain identical across the six clear size/phase conditions and both modes.

Record per-marker geometric area, true own-body gap, added native coverage and peak, base/full envelopes, required text advances and ink bounds, actual-pitch three-line extent, balanced mean natural advance and nominal pitch. Separate measurements for synthetic digit marks. Retain exact source hashes, input font hashes, render schedules and image-boundary checks. Do not collapse these into a quality score, case-detection probability, WPM estimate or familiarity correction.

Inspect all ordinary pair/repeat/mixed/punctuation pages, all18px ownership-matrix cells in both layouts, four14px phase sheets, targeted24px risks, complete candidate alphabet and Latin controls. Preserve unfavorable examples explicitly. Generated conditions beyond those actually inspected must not be described as visually validated.

## Decision rule

Support provisional acceptance only if ordinary18/24px evidence favors the closer ownership relation and no material base-identity, case-presence or neighbor-ownership cost appears. The four14px phases must preserve a credible detached cue without a new conspicuous merger. Smaller upper occupied ink and unchanged marker area support the hypothesis but cannot alone select it or imply a smaller usable line pitch. Defer if the change is merely a subtly tighter appearance with no convincing functional gain; reject this implementation if a material ordinary-size regression appears. Root makes adoption decisions after independent review. One fixed20-unit trial only; no magnitude sweep or follow-up candidate in this record.
