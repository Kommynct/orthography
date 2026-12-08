# C002: thinner overlines, deferred

**Decision: DEFER. Retain accepted R550's 100-unit overlines.** Root and independent review found no gross clear-size case disappearance or demonstrated new collision in the 80-unit trial. The available benefit does not justify promoting the reduced case signal: upper occupied ink falls slightly, while actual horizontal layout, nominal pitch, required three-line footprint and observed ownership remain unchanged. This is not a finding that 80-unit bars fail recognition or that 100 units are optimal.

## Exact intervention

Parent: `accepted/R550.svg`, SHA-256 `c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831`.

Candidate: [C002_overline80.svg](C002_overline80.svg), SHA-256 `0cd1b87daab37ebac5472fd8f20ec57f80cb006c8508f91fe9d2a8ed2d5d38cc`.

All 26 letter-case rectangles change height **100→80 units**, keeping lower y edge, x and width fixed. Base paths, mapping, uppercase base references, advances, origins, spaces and pitch stay unchanged. Width-following construction is retained. SVG invariant checks and independent inspection confirm the isolation. No active or accepted SVG was changed.

[PROTOCOL.md](PROTOCOL.md) predates candidate construction. This removes the earlier short-bar experiment's confounding width change. Existing case and feature-contingency evidence motivated inspection; it supplies no effect size or optimal thickness for R545.

## Rendered evidence

- [primary.png](primary.png), 185,036 bytes: primary 18 px, 14 px phases (0,0) and (.375,.25), equal400/natural layouts.
- [phases.png](phases.png), 236,422 bytes: primary 24 px, 14 px phases (.5,.5) and (.75,.75), supplementary 14 px sigma .65 rows.
- [Complete candidate alphabet](complete_candidate_alphabet.png): actual candidate SVG, required lower/upper/digit specimen and strong Latin controls.

The two comparison sheets include all 26 lower/upper pairs, all 62 actual identities in mixed runs, repeated capitals, mixed identifiers, punctuation and the required specimen. Frozen R545 appears separately in the primary pair comparisons. At 18/24 px the thinner marks remain conspicuous in these images, including narrow I/T/U/X/Z and wider G. No new apparent base-identity or marker collision emerged. Repeated capitals carry a visibly lighter overhead band, but horizontal gaps and the same broad grouping pattern persist; no convincing ownership or segmentation gain was observed.

At all four native 14 px phases, inspected marks remain present. Their reduced reserve of case ink is visible; secondary blurred I/T/G and identifier rows become fainter. Those degraded rows inform the cost without overriding clear-size findings. [INDEPENDENT_REVIEW.md](INDEPENDENT_REVIEW.md) documents a separate inspection reaching the same deferral recommendation.

## Measured benefit and cost

| Quantity | R550 | C002 |
|---|---:|---:|
| Base36 vertical envelope | 754.8854 units | 754.8854 units |
| Full62 vertical envelope | 929.7544 units | 909.7544 units |
| Full62 envelope at 18 px reference | 27.892632 px | 27.292632 px |
| Mean geometric area per letter marker | 32,781.594248 units² | 26,225.275398 units² |
| Nominal line pitch | 1120 units | 1120 units |
| Required three-line nominal height | 3360 units | 3360 units |
| Required three-line occupied height | 2994.8854 units | 2994.8854 units |
| Natural balanced mean advance | 391.3008015416 units | 391.3008015416 units |

The **20-unit occupied-envelope reduction is 2.1511%**, or 0.467/0.600/0.800 px at 14/18/24 px per frozen 600-unit body. A standalone uppercase specimen's ink height also falls 20 units. The required lower/upper/digit block's outer ink height does not: the first lowercase line still determines its upper boundary. No actual pitch or wrapping reduction was made or demonstrated.

Every letter marker loses exactly **20% geometric area**. Clear native added-mark grayscale coverage falls **19.8101–20.1338%** across the declared conditions; integrated coverage is a rendering measurement, not a case-detection score. All 18/24 px candidate marks retain a fully black peak pixel. At 14 px, B in equal layout at phase (.5,.5) changes peak coverage 1.0→0.941176. Under secondary sigma .65, the minimum candidate letter-marker peak is 0.774410. These are reduced signals, not measured reading errors or disappearance thresholds.

## Neutral-form eligibility

Separate D100/D80 rows add synthetic marks to the ten digit-labeled bases, using xMin+7.32631578947368, width=inkWidth−14.65263157894736 and y=true yMax+75. The actual candidate still has only its original 26 uppercase forms. These derived probes add no digit case, encodings or assignments and are not pooled with inherited letter-marker heights.

All ten synthetic marks remain visible in the inspected primary and four-phase rows, including compact node/stem forms. Clear added coverage falls 19.8317–20.1510%; synthetic7 at 14 px phase (0,0) changes peak 1.0→0.949020. This supports geometric compatibility across all 36 neutral forms in this bounded fixture, without proving trained case recognition or unrestricted future shape compatibility. Exact rectangles, areas and four-phase ranges are recorded separately in [metrics.json](metrics.json).

## Presentation correction and reproduction

The first primary sheet clipped four 24 px punctuation rows. Preserve `primary_initial_invalid_layout.png` and `metrics_initial_invalid_layout.json` as excluded presentation evidence. The identifier string was split at word boundaries without rescaling; unchanged conditions were distributed across two smaller sheets. Corrected evidence has **zero boundary-ink rows across 212 rendered frames**. All PNGs preserve native grayscale coverage; no fitted positioning or image-distance ranking was used.

From the manual experiment root:

```bash
python trials/C002/build_and_review.py
```

The script rebuilds this trial SVG, exact metrics and corrected figures from frozen R550, using existing external font inputs. It never installs the candidate. No new font, dependency installation, web search, Git action or upload occurred. No further candidate search follows this deferral.
