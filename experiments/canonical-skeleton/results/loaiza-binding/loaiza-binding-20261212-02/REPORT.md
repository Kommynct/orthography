# Loaiza E6 contextual shape binding — completed, failed admission

[Run 48920524626](https://github.com/Kommynct/orthography/actions/runs/48920524626); result commit 97548fbea81b82d2592ba7dc5e821d7a1de3a949; binding.json Git blob 23c3bb9a42befd7c9b0ad8aeb28e0d8f42da4acf. [Frozen protocol](../../../LOAIZA_BINDING_PROTOCOL.md). **DEVELOPMENT EXPOSED; no independent qualification.**

60 archive reader groups, 18,000 retained test trials; 4800 calibration rows excluded by block, pilot not pooled. Observed 11825 target, 3713 studied lure, 2462 novel lure, 0 recorded omissions; conditional on author retained cohort. Two source families 9000 trials each. Original E6 b26tw assets verified (504 used per family, registered 148x148 RGBA to 90px alpha-aperture CSS proxy; physical geometry and actual browser raster unverified). 125 crossed held-reader and held-offer-shape folds, 503–9271 train, 5–354 test. Every test opportunity predicted once. Pair support is sparse: 34699 family-specific directed pairs, 33430 single, 1238 double, 30 triple, one quadruple, none >=5. No severe individual pair claim. No raw outcomes, identifiers or protected values exported.

| Model | Full NLL | Wrong NLL | Full Brier | Wrong Brier | Absolute wrong bias | Max condition-role error |
|---|---:|---:|---:|---:|---:|---:|
| intercept | .878378 | .676360 | .508348 | .483248 | .001277 | .111616 |
| task | .865638 | .680711 | .499686 | .486965 | .000073 | .108865 |
| geometry | .878318 | .677506 | .508172 | .484346 | .001631 | .111074 |
| task_geometry | .865635 | .681843 | .499634 | .487952 | .000268 | .108807 |
| target_loss | .868850 | .693316 | .500038 | .500165 | .000169 | .104017 |
| binding | .863077 | .673114 | .498705 | .479805 | .000209 | .059214 |
| shuffled_binding | .863624 | .673474 | .499012 | .480170 | .000153 | .060424 |

Binding improves condition-role error vs task and task_geometry, but no reliable advantage over shuffled geometry: paired crossed-bootstrap full NLL delta interval [-.001483,.000317], wrong NLL [-.002131,.001353]. All four prespecified comparator admissions fail; pooled bias worse vs task, target_loss, shuffled_binding; 53/125 binding beta estimates at upper bound 24 (shuffled 97, target_loss 58). Synthetic recovery passed (true beta4, recovered sampled3.980799). Single training profile and full conditions/risk bins in binding.json. Actual wrong .343056, binding .343265; abstract .379444/.380924 and concrete .306667/.305606. These are retained-task estimates, not learned glyph confusion. No latent causal or transferable parameter claim; no further exposed-fold tuning.

Source correction history: [48919651030](https://github.com/Kommynct/orthography/actions/runs/48919651030) design-only audit initially confused unused study-array tail/ID zero and E4 material; [48919801435](https://github.com/Kommynct/orthography/actions/runs/48919801435) certified exact E6, membership and ID+1 source mapping. [48920184117](https://github.com/Kommynct/orthography/actions/runs/48920184117) strict switch-label equality rejected before outcome access. [48920359869](https://github.com/Kommynct/orthography/actions/runs/48920359869) added audit failed incomplete synthetic fixture, no outcomes. [48920415080](https://github.com/Kommynct/orthography/actions/runs/48920415080) source code lines 3399–3418 verified 1308 label-0 trials actually cue lure, 1384 label-0 not cue lure, 3308 label-1 cue lure. Realized-position feature frozen before outcome access, no dropped trials or threshold changes. Successful rerun above.

**Decision:** no admission, no observer/solver qualification, no synthesis. Existing data acquisition continues; Wyllie may provide temporal/familiarity evidence only, not an independent learned-glyph witness. Original protected reserves and German seal untouched.
