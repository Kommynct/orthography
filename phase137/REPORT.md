# Phase137 — continuous contrast extraction repair

User requested fixing the Phase136 defect and a handoff. Protocol frozen at 916f48fc11d5aaa4c1feeff918453deda8b366d0. Phase119 architecture and acceptance-v1 unchanged. No data acquisition, paid/hosted compute, new alphabet or production admission.

## Implementation

New `contrast.py` imports the frozen Phase132 geometry, Contour structure, correspondence and group masks. Gaussian smoothing followed by central-difference gradient magnitude with physical pixel-area integration replaces fixed .5 intensity isocontours. Zero image has zero signal. Deterministic Morton-order equal-mass spatial strata provide a bounded number of weighted location anchors; all positive gradient samples contribute to conditional spatial relation histograms with soft radial and angular interpolation. The actual physical gradient mass, divided by 2*H, weights the query (relative transform mode separately normalizes mass). No independent feature normalization or fixed intensity cutoff. Conditional histogram matching and assignment are inherited, not a new calibrated human model. `SetObserver` subclasses the historical class and swaps extraction for every intact/blur/contrast/erosion/group query. Frozen Phase132 files and Phase135 solver unchanged: subsequent experiments must explicitly import the new observer. Numerical choices (.55 px default blur, radial smoothing, Morton order, sample count) are engineering choices, not psychophysically estimated constants. Finite anchors and cumulative floating-point interpolation may still lose spatial detail; gradient tails can represent subthreshold signals. Mathematical nonzero contrast is not proof of visibility or recognition. Do not equate new and old absolute signal units.

## Exact witness replay

Verified Phase132 observer Git blob d6bf0b07260f1e5f48bbdc759866cea1279ac906 and Phase135 evidence archive blob 894071c460679d12fd670eaafa7b7a047e48c1a9. Load original target/rival geometry from collision/witness.json inside archive. Both directions, every intact, ordinary variant and group query (32 total at each resolution). Original 2x/n20 margin reproduces exactly -0.023001049177389155. Worst partial group/ordinary margin is target0, query10, half_group at all three resolutions, both observers:

| Scale, samples | Old margin | Continuous margin | Continuous complete-loss minimum |
|---|---:|---:|---:|
| 2x,20 | -.023001049177 | .131868421786 | -.023727412645 |
| 4x,48 | -.022005766727 | .145396189161 | -.029136363928 |
| 6x,96 | -.022133048405 | .145475304168 | -.029467486838 |

All non-complete-loss variants of this pair have positive corrected margins; actual complete group loss remains ambiguous. This is an exposed engineering regression witness, not a human response or blinded validation.

## Attenuation and frozen controls

Synthetic isolated disk and separated larger disk: attenuation levels 1,.8,.6,.5,.4,.2,.05,.01,0. Uniform-fade gradient mass scales linearly within 1e-12 relative tolerance; anchors and conditional histograms invariant to uniform nonzero contrast within tested floating-point tolerance. In combined query, local gradient mass decreases monotonically as one isolated part fades. At 2x/20 old isolated half contrast signal 0; corrected .124152721587, 1% .002483054432, true blank 0. At 4x/48 half .125182534484, 6x/96 .125389853969. Blur sigma .35,.55,.95,1.4,2 native px retains positive half-contrast gradient evidence with decreasing mass across tested widths. No human threshold inferred. Close-component interference and general crossover/bridge control reruns not completed here; group-mask implementation unchanged.

| Frozen coherent six | Old partial-group minimum / wrong rows | Corrected partial-group minimum / wrong rows |
|---|---:|---:|
| 2x/32 | -.002386126 / 1 | .015855243 / 0 |
| 4x/64 | -.000189329 / 1 | .040674123 / 0 |

Coherent ordinary recognition all positive at both scales, though its minimum ordinary margin decreases .0339975→.0158552 and .0715061→.0406741. Native margins identical. Full-group-loss still one wrong row at each scale, with more negative minima (-.053973 and -.041789). Translated and tiny-satellite copy sets still show negative ordinary and partial-group minima at both scales (not human recognition data). Transform computation disabled in these controls; reported transform field defaults to intact correspondence, not a new transform test. No new sequence or full alphabet experiment.

Attempted complete Phase129/DejaVu retrospective run exceeded 200s execution allowance after the old Phase129 result; no claim that the complete corrected comparison or font run finished. Bounded replacement `retrospective.py` evaluates seven previously named conflict labels b,4,t,w,2,i,q against all 37 alternatives at 2x/24 (same nominal canvas; approximate raster-derived conventional font). No random or blind selection. All seven rejected-129 partial-group rows were ambiguous under old observer, none under corrected; all seven remain ambiguous under complete loss. Conventional seven partial-group ambiguous 5→2, complete loss remains 5/7. Corrected partial-group minima .023374109929 for rejected-129 and -.014506981732 for conventional subset. This comparative specificity failure is important: merely making the known rejected alphabet numerically easier than ordinary glyphs does not establish recognition. The extractor fixes a defect, but the conditional spatial matching/readout and ownership hypothesis weights remain unvalidated. Do not optimize this score into a production alphabet or tune to exposed witness/control results.

## Evidence and replay

Exact source blobs: contrast.py 1385daf523c0f7450e5353291f7b948bdffeb8dd; check.py 9b3069d3d912e437f3bcd734e0f79f63a4699b70; retrospective.py 4180b9849c1bc315bb4398581ad16db465bd3626. All 12 completed result JSONs and these 3 sources in evidence.zip, 17530 bytes, SHA256 afef0d6a8238732b232b2f3e1d910e72205d3e36a03515994b21233315310bdd, Git blob 80ab9ba346f03f448d9f8da7af23d4cd49ebef0c. All four transferred blobs verified byte-for-byte by Git hash. Local execution from repo-shaped workspace, no new dependencies; historical exact geometry archives required by frozen fixtures. Evidence ZIP paths relative to phase137. Commands:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/check.py witness 2 20
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/check.py witness 4 48
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/check.py witness 6 96
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/check.py fade 2 20
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/check.py fade 4 48
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/check.py fade 6 96
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/check.py controls 2 32
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/check.py controls 4 64
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/retrospective.py 129 old
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/retrospective.py 129 continuous
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/retrospective.py font old
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase137/retrospective.py font continuous
```

No claim of independent checkout replay, complete-group recognition or validated human probabilities. No changes to historical acceptance or frozen fixtures.

## Next

Retain continuous contrast extraction as a tested numerical correction, not admitted observer. Prioritize set-conditioned learned identity likelihood, ownership uncertainty and physically supported persistent relationships using acquired human evidence within its task limits (Phase124/125/126/127); distinguish visibility, conditional rival selection and joint sequence accuracy. Compare frozen vs limited adapted readouts on genuinely independent held evidence, do not reuse exposed evaluations as blind. Investigate remaining complete-loss/partial-group false preferences without pretending worst-case arbitrary component deletion represents human grouping. If a concrete empirical gap remains, prioritize narrowly justified public data from Phase136 before requesting a short blinded experiment (not generic alphabet training); no broad downloads. Preserve conventional comparisons, transform and actual native/sequence safeguards. Only after meaningful independent discrimination checks support a fresh bounded joint diagnostic integrate the repaired extractor with coherent signed-region/free-cubic feasible motion from empty. Never reuse rejected geometry or simply rerun failed Phase135 initialization. All 36 identities, actual monospace advance, mapping and contextual/number stresses must remain joint; no qualification without immutable independent acceptance and fully learned human fluency.
