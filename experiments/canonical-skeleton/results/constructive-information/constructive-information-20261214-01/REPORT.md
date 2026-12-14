# Phase205 — representation pass, constructor rejected

[Run 49300976465](https://github.com/Kommynct/orthography/actions/runs/49300976465), archive 97a1fdd053fcab97d5668a3a8c3ff8f010fbb6d0. 15/15 tests, 28/28 source pins, three font hashes verified. [Summary](summary.json), [actual geometry](controls.png), [actual minimized skeletons](minimized-controls.png). No alphabet or gate change.

Variable radius, branches, ring, disconnection, fill and subtract controls worked; all seven controls including empty stable under 49→97 quadrature. Maximum mean absolute raster difference .000128. Not vector/native export certification. 

| Control | Method | Weakest attenuated ink contrast | Worst legacy fine skeleton similarity | Flags/18 |
|---|---|---:|---:|---:|
| 0 | random | .034963 | .986996 | 18 |
| 0 | directed | .107975 | .993985 | 18 |
| 1 | random | .154628 | .990916 | 8 |
| 1 | directed | .112557 | .917668 | 9 |

18/24 and 22/24 identical within each matched arm; boundary sites sampled only near existing ink, so wider-cell access was not decisively tested. All final bodies connected but first directed control has span 7 vs original 13.5, random second area 12.8 vs original 56.4. Visual review: changes largely alter mass and taper or erase strokes, not actual structural configurations. Minimized skeletons collapse repeatedly to line or shallow bend. More ink contrast is not positive configural information.

Exact continuous translations, isotropic scale, axis scale, rotation, reflection recover to <1.5e-9 bidirectional RMS. Combined case 3.42e-10 forward but .04031 reverse: R D reflection model is not closed under inverse when scaling and rotation do not commute. Correct with R D R/reflection or equivalent bounded affine representation. Distinct curve RMS .0876/.1237, controlled bend .0364/.0381; no calibrated decision threshold. DejaVu Sans Mono bd .9941 legacy minimized14, cl .7409, ox .4769; rejected tu .8800, y5 .8386, q8 .7885. Neither legacy cosine nor nearest-neighbor residual alone establishes human confusion. Retain all original checks.

Next [Phase206 protocol](../../../CONFIGURAL_CONSTRUCTOR_PROTOCOL.md): constructive broad continuous axis changes, split and attach free curves, actual visible distributed differences, anti-collapse controls, inverse-closed affine witnesses; no alphabet generation.
