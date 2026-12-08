# C002: overline thickness only

Written before candidate construction or comparative rendering. Parent: accepted/R550.svg, SHA-256 `c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831`. Frozen R545 remains a separate baseline. No active geometry will change in this trial.

## Intervention and hypothesis

Change every capitalization rectangle height from 100 to 80 source units. Preserve each rectangle's lower y edge, width-following x/width, all 36 base paths, uppercase base references, mapping, declared advances/origins, spaces, baselines and nominal pitch. This isolates thickness from the earlier short-bar experiment's simultaneous width/thickness change.

Hypothesis: the smaller roof band may retain a conspicuous generic case cue while reducing upper ink extent and excess marker weight. The predicted full-envelope saving is at most 20 units: 0.467/0.600/0.800 px at 14/18/24 px per frozen 600-unit body. Nominal pitch, advance, wrapping and any block measured from that unchanged pitch should not improve. No line-pitch change is authorized here.

Predeclared costs: marker area falls 20%; ordinary raster sampling can alter the effective loss and phase variation. Thinner marks may be less detectable, encourage missed case, or change perceived ownership. Lower-edge anchoring leaves the body-to-marker gap unchanged. Reduced ink alone is not evidence of improved comfort or recognition.

## Conditions and evidence

Use the existing SVG loader and direct vector coverage renderer, fixed 600-unit reference body, black on white, native raster output. No identity fitting, rescaling, independent recentering or spacing optimization. Equal400 and declared natural layouts appear together. Parent and trial use identical rendering origins/baselines within each comparison. R545 is identified separately because its bases and marker widths differ.

- Primary 18/24 px at phase (.375,.25): all 26 lower/upper pairs, all 62 identities in continuous mixed sequences, required lower/upper/digit specimen, mixed identifiers and punctuation using the already available Noto fixture. All 26 repeated-capital triplets at 18 px; selected narrow and wide repeats additionally at 24 px.
- Sampling 14 px: phases (0,0), (.375,.25), (.5,.5), (.75,.75), all 26 lower/upper pairs in both layouts. Parent and candidate are compared directly; frozen R545 is retained in the primary comparison.
- Secondary only: 14 px, phase (.375,.25), Gaussian sigma .65, short mixed-case/repeated sequences. These degraded rows cannot override clear-size inspection.
- Complete candidate alphabet from its actual SVG, plus whole-inventory mixed sequences. This is visual engineering review, not human trial data or a claim that every possible pair/context was inspected.

Measure SVG invariants, marker areas and native added-mark grayscale coverage for each capital/condition, phase ranges, true full/base vertical envelopes, exact advances and required-specimen ink bounds. Record nominal pitch/block heights separately from occupied ink. Retain exact strings and hashes. Do not infer case-error probabilities, reading speed, confidence or human visibility from coverage.

### Neutral-form eligibility supplement

Before editing, add synthetic marks to the ten digit-labeled base shapes in a separate rendering fixture only. Each synthetic rectangle uses xMin+7.32631578947368, width=baseInkWidth−14.65263157894736 and y=true yMax+75, with height100 versus80. Show 18/24 px and all four14 px phases in equal/natural layouts, recording coverage separately. These are geometric mechanism probes across all36 identities, not digit capitalization, encoding changes, reassignment or SVG additions. Inherited letter-marker y positions stay exact in the primary experiment; do not pool these newly derived digit heights with letter results.

## Decision rule

Recommend provisional acceptance only if actual primary renders preserve clear case presence, base identity and ownership across the full affected inventory, without an observed material interaction regression, and the limited vertical/weight benefit seems useful enough to justify reduced signal. Otherwise defer or reject. Either outcome is allowed. Explicitly retain any unfavorable phase or sequence. The root makes the acceptance decision after reviewing evidence; this script never installs the candidate.

Existing evidence: case/SOURCES.json (Arditi & Cho 2007; Kinoshita et al. 2021), baseline/HUMAN_EVIDENCE.md and protocol/EVIDENCE.md (including feature-contingency/crowding evidence). Those findings motivate separate case and ownership checks; none establishes this marker's optimal thickness or a trained R545 benefit. No broad new literature search, font creation, dependency installation or upload.
