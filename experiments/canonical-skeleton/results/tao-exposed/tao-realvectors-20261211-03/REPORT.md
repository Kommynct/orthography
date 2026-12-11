# Auckland pictogram source-only probe (EXPOSED; NONQUALIFYING; NOT HUMAN-QUALIFIED)

Authoritative sources: [Hamm et al. (2018)](https://doi.org/10.1167/18.3.13) and
[original 10 SVG outlines](https://github.com/dakinlab/OpenOptotypes/tree/6ac435c63893ddb6706ec08dfdc1a6bf381a8d39/TheAucklandOptotypes_TAO/svg-stroke).
Credit Dakin Lab; upstream materials CC BY-NC-SA 4.0. No glyph art redistributed.

**Important:** original displayed pixels, per-trial viewing sizes, and raw human
target-to-chosen counts are unavailable. The paper's pooled/rounded error matrix
is already exposed, so this cannot lift the Phase186 or prospective observer gate.

## Model-only top ten directed predictions at 128-pixel drawing scale

| Predicted target | Predicted choice | Model probability (conditional on a response) |
|---|---|---:|
| car | duck | 0.0416 |
| duck | car | 0.0416 |
| tree | flower | 0.0416 |
| flower | tree | 0.0416 |
| rabbit | duck | 0.0414 |
| duck | rabbit | 0.0414 |
| heart | flower | 0.0408 |
| flower | heart | 0.0408 |
| rocket | car | 0.0408 |
| car | rocket | 0.0408 |

## Rendering dependence

Pixel scale | Top-ten overlap with 128 px
---|---:
64 px | 10/10
256 px | 10/10

## Diagnostic: are incorrect identities meaningfully differentiated?

Model largest rival fraction **conditional on an incorrect response**: 11.49%.
Uniform lapse contributes **99.04–99.81%** of predicted wrong-choice mass.
Wrong-rival normalized entropy across targets: 0.999948–0.999999 (1 = uniform).
A nearly flat confusion ranking cannot validate a model's worst-pair mechanism.

The paper's pooled Figure 5 shows at least one regular-format row with
correct response ≈0.76 and a single wrong rival ≈0.12, so that rival
takes ≈50% of *its* observed errors. This descriptive mismatch does not
constitute exact-pixel, trial-level or prescored human evaluation:
the row's glyph mapping and varying presentation sizes remain unverified.

Optical blur uses fixed pixel sigma 0.85/1.8/3.2, not retinal angular size.
The Collins beta/lapse are transferred without human validation and are
both at the exposed development grid maxima. No absolute-risk inference.
Source SHA256 and all model-only matrices in [results.json](results.json).
