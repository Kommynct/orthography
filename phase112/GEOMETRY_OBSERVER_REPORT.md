# Phase 112 — multishift geometry and original observer results

## Geometry failure mechanism and intervention

Source and raw evidence commit 41c6f57775274a573b0226a963a6bf9b1afc5cc5. Archive subpixel-edit-evidence.zip, 420722 bytes, SHA-256 24ffc1754663a8d5c012265e95394df914935864bf72012fb1e1c0970a923497, Git blob 8103cdbd4c0c17bcf4255539513bb9164d2db5a4. All 16 controls, local/compensated/repeated edit attempts, WKT, traces, checkpoints, source and environment retained. Local CPU only. Protocols SUBPIXEL_TOPOLOGY_PROTOCOL.md (e5247b0), LOCAL_EDIT_PROTOCOL.md (3ab4661), REPEATED_EDIT_PROTOCOL.md (28d196f). Existing Phase112 geometry targets and outputs used strictly as development diagnostics, not candidate seeds.

Original loop 111001 had two extra components with area .068822 and .070852 square px, entirely outside the target, yet deleting either raised exact single-grid native loss. The original raster phase was underdetermined. Nine independent shifted area grids (0, ±1/3 on each axis, one-pixel border) improve geometry estimation; separate four shifted grids (±1/5 on each axis) are holdout. Four new curved fixtures (ellipse, off-center annulus, curved overlap, cubic lobed plus detached region) start from empty geometry. Training loss is supervised geometry error, not a perceptual metric. Multi-grid gradient oracle absolute error 8.98855e-10. All accepted edits valid and monotonically improve exact training loss. Initial long cut-ring call timed out; unchanged iteration budget rerun in two-iteration checkpoint chunks, terminated after seven. Interrupted and terminated geometry-state replay assertions passed on the tested cross/zero-loss paths; full production joint restart not certified.

| Experiment | Mean IoU | Exact component/counter count |
|---|---:|---:|
| Original twelve Phase112 results | .971133 | 10/12 |
| Nine-grid refit of same twelve | .981470 | 7/12 |
| Four new curved controls from empty | .998054 | 3/4 |
| All sixteen after multishift | .985616 | 10/16 |
| After compensated edit, one per wrong-topology fixture | .987604 | 14/16 |
| After bounded repeat and useful-feature controls | .988378 | 15/16 |

Holdout loss original twelve mean .0592436 -> .0321085 on refit. All sixteen holdout mean .0241413 after multishift, .0128175 after compensation, .0115032 after repeat. This is not a matched compute comparison. Higher raster fidelity can worsen topology; do not promote raster loss as a recognizability objective.

Global motion failed at all eight halvings for 111001 cross, 111001 branch/satellite, 111011 cross, despite gradient norm .331225/.262387/.273094. Contiguous arc-local updates improved exact train loss .123754→.082106, .142229→.092881, .142957→.093943 respectively; all three improved held-out area. Whole component/hole edits can be locally compensated by refitting remaining boundaries before accepting the transaction. One compensation pass repairs four false holes; repeated edits additionally repair one branch/satellite. Fresh annulus and lobed/satellite reject all deletion/fill attempts, preserving their useful hole and detached component. One branch remains five components versus two expected, IoU .9820655; no improving compensation proposal at the bounded local search. Do not delete small components based on area, nor treat exact topology on controls as proof of reading.

## Fresh KerNet2 original inference

Protocol KERNET2_FRESH_PROTOCOL.md (29f2165); source kernet2_fresh.py. v1 run [47708747969-1](https://github.com/Kommynct/orthography/blob/results/47708747969-1/results/index.json) failed after original weights and HDF5 reader loaded, because Shapely rejected a resampled self-intersecting source contour. MATLAB inpolygon explicitly supports self-intersection (https://www.mathworks.com/help/matlab/ref/inpolygon.html); documented pentagram gives 8 inside/on (nonzero winding gives 8, parity gives 7). Source-local reproduction found 13/1000 such contours. Corrected nonzero winding for those inputs (de3f35e), no exclusions, removed redundant normalization; failed claim released only after inactive result verified. Original source functions recovered and inspected; actual centroid = vertex mean, resamplePolygon closes and resamples polyline then omits duplicate endpoint. Scratch h5py wheel hash verified from PyPI; no runtime lock edit or weight redistribution.

Corrected run [47709290071-1](https://github.com/Kommynct/orthography/blob/results/47709290071-1/results/index.json) succeeded, exact derived output results/kernet2-fresh/generated/kernet2-fresh.json, blob f3d455693240f3193f4a628ccb7dfba6c663afdb. Original H5 and JSON digests match Phase111. NumPy vs Torch independent forward max absolute difference 2.38419e-7 on first eight. Fresh vs stored 1000×22 output MAE .0487168, max .8177625, RMSE .0747003, distance Pearson .9595168, Spearman .9566051, same nearest rival .373. Fresh versus full 40D stored ShapeComp distance Pearson .8912994. Thus actual weights executed successfully but published reference numerical parity is NOT established; potential preprocessing/version differences unresolved. No post-hoc adjustment to match outputs. Exact equal outer contour for solid and hole-bearing region produces distance zero; direct hole-preserving raster distance .953996 is out-of-domain.

## Fresh human transfer

KERNET2_HUMAN_PROTOCOL.md (07157db), source kernet2_human.py (3d483fb), successful bounded run [47709760447-1](https://github.com/Kommynct/orthography/blob/results/47709760447-1/results/index.json); results/kernet2-human/generated/kernet2-human.json, blob 9d9d6a254f124c417a413346079935fd42cce171. All original weights/input SHA checks, 250 original human-rated unfamiliar-shape pairs and 14 observers; fresh Pearson -.891348, Spearman -.900538, full stored ShapeComp -.904014 / -.910780. Fresh-vs-stored pair distances r=.961858. No training, calibration or reference-fitting.

Independent Demiralp ten-symbol analytic path reconstruction (not exact browser pixel rendering), original path source blob verified, human five dissimilarity kernels and 4,800 distinct-symbol raw triplet judgments. Actual nearest-rival agreement and raw task accuracy:

| Model | L9 Pearson | L9 Spearman | L9 nearest rival | Reference matching | Odd symbol |
|---|---:|---:|---:|---:|---:|
| Original outer-only KerNet2 | .631586 | .690635 | 1/10 | .64875 | .736667 |
| Direct hole-preserving raster, out-of-domain | .064698 | .023660 | 1/10 | .499167 | .334583 |
| Human L9 cross-task reference | — | — | — | .73604 | .91792 |

Chance reference matching .5, odd symbol 1/3. Source-disjoint evidence shows major failure in mutual ranking of simple geometric marks; direct raster workaround near chance. Cross-task reference is human-derived on shared stimuli, not an independent participant/family ceiling. No confidence interval/reading transfer asserted. No raw third-party participant data or model weights retained in repository. Exact model remains useful as a naturalistic diagnostic comparator, not a sole recognition objective and not admitted for arbitrary glyphs. Retain all results and do not keep optimizing to its distance.

## Next decision

Geometry access is materially improved, but not certified: one exact-topology failure, curve/export/refitting and full joint optimizer remain. ShapeComp original transfer fails in glyph-like domain; Watson–Ahumada physical letter recognition and Freeman–Simoncelli context/crowding remain required; independent human structural validation still needed. Do not relax acceptance-v1. Current AGENTS prohibits synthesis before both gates, while solver admission explicitly requires full joint 36-way construction and observer development needs novel set-relative counterexamples. Before running an actual 36-way diagnostic optimization with unadmitted observers, seek user authorization to separate strictly nonqualifying developmental full-count experiments (not a release or passing candidate) from production synthesis, preserving every independent qualification and human reading gate. No alphabet created.