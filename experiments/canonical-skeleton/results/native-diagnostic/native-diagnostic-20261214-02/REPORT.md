# Phase199 — native negative-control evaluation

**Scoped controls complete; no observer qualification.** [Run 49280962311](https://github.com/Kommynct/orthography/actions/runs/49280962311), job 151623380946; 20/20 tests, 3/3 exact reference font hashes, 21 input pins. [Archive 3ee9bf05bedf3357da9cf38e891810de43aaf9dd](https://github.com/Kommynct/orthography/commit/3ee9bf05bedf3357da9cf38e891810de43aaf9dd), [summary](summary.json) SHA256 b9950b6d05589aef2cd229ce5fb896d4e5ed6a08822595ddb245c81670e43ef7, [details](details.json) b1b3272f259a73b03b254af5c02ea1f2fb2a71d3f50a256f48b4b39e9c9497b8, [matrices](matrices.npz) adb75beb136ce4efb2226af9f6ab7c004b8e36196ec38b696a0b63dbc0692b2e. Area max error 8.53e-13, optical parity max 7.30e-6 within frozen 5e-5. Python 3.13.5, FreeType 2.14.3, Pillow 12.3.0, NumPy 2.3.5, SciPy 1.17.0. Connector fixture replay exact 1,134/1,134; Node 22.23.5/V8 12.4.254.21-node.57 differs at 150 numeric values, six exceed 1e-8, maximum 2.6588079068e-4. All hosted elastic outputs excluded; original failure preserved. No human outcomes, fit, protected access or generation.

## Results and falsifiers

24px clean minimum directed margins (higher is larger geometric separation, not lower human error). Best conventional control is per metric, not a single selected font.

| Model | Rejected Phase152 | Best of three Latin fonts | Qualitative Phase152 family AUC |
|---|---:|---:|---:|
| Pixel RMS | .25622 | .13080 | .591 |
| Multiscale optical cosine | .04385 | .03474 | .659 |
| Shift-tolerant pixel | .21369 | .13080 | .603 |
| Spatial contour | .13218 | .09792 | .696 |
| Local contour | .08681 | .06446 | .708 |
| Contour amount | 0 (26 ties/nonpositive) | 0 | .610 |

All five substantive clean minima prefer the rejected alphabet; clean model agreement is not a safeguard. Pixel vs optical agree on 18/36 nearest rivals and 0/5 worst identities on Phase152; conventional 23–30/36 and 2–3/5. Rejected geometry has wider ink-mass range (46.7–149.1 native pixels vs Latin range 41.3–103.0), fixed 14px advance vs font-specific actual advances. Nominal em, renderer, x-height, ink and line pitch are not matched perceptual conditions; cannot attribute ordering solely to shape. Qualitative family labels are not human confusion measurements.

- Blur 1.8px: Phase152 optical one nonpositive directed margin, Latin zero in all three; pixel 0 vs Latin 7–13, so metrics reverse. Half contrast: optical exactly invariant, pixel 3 Phase152 vs 0–1 Latin failures. Pixel is not a calibrated contrast objective. Shift-tolerant pixel and spatial/local contours tolerate the specified integer shift but fail under other perturbations.
- Erosion: rejected optical 0 failures, pixel 33, spatial 26 among only 32 eligible rows. Latin erosion leaves only 2–8 structural rows eligible. Do not reward absent rows or enforce severe 1px erosion as a universal requirement; it destroys many ordinary strokes.
- Mirror and 180-degree stress: Phase152 32–33/36 optical wrong-or-tied, Latin 22–31. This is a transform-specific warning, not a human rotated-reading requirement. Transform comparisons must also test *cross-other* similarity independent of self-transformation cost.
- Central-band attenuation: Phase152 optical zero failures, spatial/local zero, Latin optical zero but contour local 2–9. Single fixed band cannot resolve prior scattered-mark failure.
- All 36 same-flanker geometric strip/crop comparisons have positive margins; rejected geometry still wins both pixel and optical minima for every tested advance/region. Full strip distance diluted by common neighbors, e.g. at 14px advance Phase152 pixel .17407 vs crop .33547; DejaVu .08286 vs .15969. Crop normalization and max-ink composition are not human crowding or a spacing law.
- Contour amount is not an identity discriminator. It remains a descriptor, not an objective. Historical elastic/coherent metrics still useful as explicit archive comparators, not fresh hosted inference.

## Development decision

Human evidence supports sensitivity to degradation and contextual effects; it does not establish any particular geometric margin, cohesion rule, spacing, complexity, or connectedness. Use separate relative perturbation margins, exact transform/shape specificity, component-loss challenges, native raster validity and case/style/sequence checks as *falsifiers* for bounded generation, not as sufficient acceptance. No scalar pooled winner; no clean metric or geometric context score may override failures. The earlier 147-component field negative (all 36 fragmented) requires a specific intervention; test local component attenuation including eroded-core separation, rather than forcing a single component or optimizing its number. Distinguish missing partial-loss opportunities from successful outcomes. Test the intervention on conventional and both archived negatives; use no historical geometry as seeds. Advance fixed and deliberately not optimized. Unknowns: independently calibrated wrong-identity risk, sequence recognition, automaticity, sustained comfort, real font/terminal and fully learned reading. Proceed to the distinct [Phase200 exploratory protocol](../../../ROBUST_JOINT_PROTOCOL.md). Formal gates unchanged.
