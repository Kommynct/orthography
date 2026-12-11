# Collins observer: fixed-renderer sensitivity (development only)

**NO QUALIFICATION.** Original deployed pixels unavailable. These are arbitrary
schematic-source perturbations, NOT a test of human visual robustness.
Baseline calibration learned from the other ten exposed readers, then
held fixed across all 14 rendering variants. No favorable-render selection.

| Source rendering | Optical full NLL ↓ | Optical top-10 ↑ | Wrong-risk MAE ↓ | No-bias full NLL ↓ |
|---|---:|---:|---:|---:|
| baseline | 1.7207 | 0.90 | 0.1441 | 1.7252 |
| stroke_0.3 | 1.7258 | 0.90 | 0.1477 | 1.7323 |
| stroke_0.45 | 1.7218 | 0.90 | 0.1445 | 1.7272 |
| stroke_0.9 | 1.7241 | 0.90 | 0.1455 | 1.7271 |
| stroke_1.2 | 1.7344 | 0.90 | 0.1535 | 1.7366 |
| offset_-0.35 | 1.7205 | 0.90 | 0.1441 | 1.7250 |
| offset_+0.35 | 1.7205 | 0.90 | 0.1441 | 1.7250 |
| scale_0.8 | 1.7205 | 0.90 | 0.1440 | 1.7250 |
| scale_1.2 | 1.7203 | 0.90 | 0.1439 | 1.7250 |
| contrast_0.35 | 1.7207 | 0.90 | 0.1441 | 1.7252 |
| contrast_0.65 | 1.7207 | 0.90 | 0.1441 | 1.7252 |
| light_polarity | 1.7207 | 0.90 | 0.1441 | 1.7252 |
| joint_low | 1.7232 | 0.90 | 0.1454 | 1.7292 |
| joint_high | 1.7313 | 0.90 | 0.1518 | 1.7339 |

## Pose-sensitive skeleton (frozen baseline fit)

| Rendering | Status | NLL | Top-10 recall |
|---|---|---:|---:|
| baseline | valid | 1.7469 | 0.20 |
| stroke_0.45 | valid | 1.8381 | 0.00 |
| stroke_0.9 | valid | 1.6952 | 0.50 |
| offset_+0.35 | valid | 1.7136 | 0.40 |
| scale_0.8 | valid | 1.7307 | 0.20 |

## Interpretation

- Stroke thickness, anchoring, and physical scale are hypotheses, not exact source rendering.
- Contrast/polarity are removed by exact foreground normalization; unchanged scores
  under these controls prove only an algebraic property, NOT human contrast tolerance.
- No-bias column removes learned global rival popularity, using a separately
  fitted baseline precision/lapse. Directional effects may still arise from
  row normalization of symmetric distances.
- Reader-held-out comparison shares the nine presented stimuli; never source-family independent.
- Original engine similarity, acceptance protocol, reserves and glyph inventory untouched.

See [full metrics and fixed grid](sensitivity.json), [source reconstruction examples](sensitivity_figure.png),
the original [nine-symbol illustration](approximate_stimuli.png), and manifest hashes.
