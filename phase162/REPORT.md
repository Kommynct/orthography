# Phase162 — untouched-reader validation: positive elastic transfer, DINOv3 advantage, sparse worst-pair support

Protocol and adapter frozen before first HOLD access in ce0ce394e2fb9ee1b5ed23b004e96e257f5ddbfd. No parameter fitting, selection on HOLD, new dataset acquisition, synthesis, independent 1shot_2020 reserve access, or acceptance-v1 changes. Evaluate actual wrong choices from the 75 previously unopened reader files assigned by Phase160. This validates source transfer from Phase153 Tiedemann training and new readers relative to Phase160/161, not new families relative to the exposed 50-reader DEV set; 68 stimuli shared. All 125 reader outcomes are now exposed for any subsequent model development. No future claim that these readers constitute an untouched holdout.

## Exact execution and provenance

Frozen inputs Phase160/FROZEN.json a05325fc881410332ff4b26f68c659495c7b4e4e and Phase161/INPUTS.json ba5be6969485d42a19d434b3fc257da24de4e34e. Original elastic replay, source ZIP verification, 96px area-integrated rendering, all 18 predictor variants and choice scorer unchanged. Phase161 archived Python parity on nine fixtures only, max cost difference .000181137; no claim actual Python execution on all images or full runtime parity. DINO/CLIP/CORnet/ConvNeXt are fixed published distances, not freshly run checkpoints; exact checkpoint versions remain unverified. CORnet and luminance influenced the original distractor sampling; all models evaluated under those selected offers.

Initial combined connector call exceeded tool-call budget; packed exact seven unchanged source files into source-bundle.json in 6e01f91f55f1603dace4f7dd916397b3e90eb242, blob 2a20e714d0e6f2551c877e3405dde4b2c7335d98. Verified each bundled source byte digest and pinned archive/PNG/reader blobs. Executed eight bounded shards, starts 0,10,20,30,40,50,60,70, sizes 10,10,10,10,10,10,10,5. Verified full manifest order and disjointness from DEV. Original scorer, bootstrap seed 16001 and 2000 paired reader draws unchanged except partition size. Recovered all 5100 valid trials, 5010 correct, 90 wrong, 75 trials per target; all rotation fields zero, 450 excluded practice and 300 other rows, no missing/illegal choices. All exact aggregate sufficient statistics and source hashes committed. Aggregate result commit 498e784ec7d98dd09c4ca7904106f041fabc5733, blob ef15bbeac5e6bfb63d811c9bc57f399cae8f8c3b. No raw response rows or images committed.

## Results

Wrong-rank is normalized rank of actual incorrect choice among five legal incorrect alternatives (1 best, .5 chance). Top1 fractional for ties; NLL uses fixed exp(-rank) normalized over five wrong rivals and is not calibrated likelihood of actual identity across all trials. Macro rank averages target rows with errors. Tail count rank compares aggregate conditional mass to highest observed wrong count among offered rivals; the uniform model itself scores .690013 because frequent offers affect counts. Exposure-adjusted tail divides observed and predicted conditional mass by number offered on wrong trials; it still conditions on an error, not all valid trials.

| Model | Wrong rank | Wrong NLL | Top1 | Macro rank | Worst target | Count tail rank* | Row L1 | Exposure-adjusted tail >=2 offers* |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| uniform | 0.500000 | 1.609438 | 0.200000 | 0.500000 | 0.500000 | 0.690013 | 1.544198 | 0.500000 |
| pixel64 | 0.702778 | 1.640803 | 0.444444 | 0.595839 | 0.000000 | 0.664760 | 1.381440 | 0.729365 |
| pixel16 | 0.725000 | 1.551914 | 0.477778 | 0.635346 | 0.000000 | 0.709613 | 1.315305 | 0.804365 |
| ink | 0.619444 | 1.974137 | 0.388889 | 0.588903 | 0.000000 | 0.654993 | 1.414794 | 0.574444 |
| MDL | 0.704167 | 1.573452 | 0.325926 | 0.699472 | 0.250000 | 0.786018 | 1.304076 | 0.704286 |
| symbolic | 0.809722 | 1.117755 | 0.582407 | 0.673260 | 0.000000 | 0.721083 | 1.282198 | 0.775556 |
| dino_small_layer6 | 0.769444 | 1.374137 | 0.522222 | 0.665298 | 0.000000 | 0.716127 | 1.229685 | 0.904365 |
| dino_small_layer13 | 0.861111 | 1.007470 | 0.766667 | 0.705401 | 0.000000 | 0.739403 | 1.173524 | 0.911111 |
| dinov3_base_layer6 | 0.766667 | 1.385248 | 0.500000 | 0.667557 | 0.000000 | 0.706596 | 1.269539 | 0.857143 |
| dinov3_base_layer13 | 0.891667 | 0.885248 | 0.833333 | 0.749691 | 0.000000 | 0.773457 | 1.082547 | 0.966667 |
| convnext_tiny.fb_in1k_layer1 | 0.719444 | 1.574137 | 0.455556 | 0.618440 | 0.000000 | 0.671973 | 1.358976 | 0.787698 |
| convnext_tiny.fb_in1k_layer3 | 0.850000 | 1.051914 | 0.677778 | 0.727447 | 0.000000 | 0.762463 | 1.209376 | 0.768254 |
| vit_large_patch14_clip_224.openai_layer11 | 0.716667 | 1.585248 | 0.400000 | 0.687203 | 0.000000 | 0.732740 | 1.239371 | 0.840873 |
| vit_large_patch14_clip_224.openai_layer23 | 0.800000 | 1.251914 | 0.555556 | 0.688236 | 0.000000 | 0.739620 | 1.220881 | 0.912698 |
| cornet_layer3 | 0.869444 | 0.974137 | 0.777778 | 0.713426 | 0.000000 | 0.739506 | 1.160930 | 0.916667 |
| elastic_replay | 0.833333 | 1.118581 | 0.700000 | 0.660273 | 0.000000 | 0.672531 | 1.248823 | 0.788889 |
| shared_frame | 0.833333 | 1.118581 | 0.700000 | 0.660273 | 0.000000 | 0.672531 | 1.248823 | 0.788889 |
| credit_only | 0.852778 | 1.040803 | 0.766667 | 0.682099 | 0.000000 | 0.688081 | 1.187765 | 0.833333 |

*Aggregate tail ranks use separate numerical tie audit below; all other metrics exact frozen outputs.

Primary contrasts (paired reader 95% percentile intervals, conditional on the same stimuli and sampled readers, not family bootstrap):
- Frozen elastic vs pixel64 rank +.130556 [.057692,.210000], wrong NLL -.522222 [-.841463,-.230769].
- Frozen elastic vs uniform rank +.333333 [.272436,.392857], wrong NLL -.490857 [-.728952,-.248433].
- Credit-only vs frozen elastic rank +.019444 [-.002525,.041176], wrong NLL -.077778 [-.164835,.009524]. Direction and magnitude closely replicate DEV (+.019231 rank, -.076923 NLL); uncertainty includes no improvement.
- Credit-only vs DINOv3 rank -.038889 [-.073864,-.003472], wrong NLL +.155556 [.013158,.295455]. Original elastic vs DINOv3 rank -.058333 [-.090625,-.022727], NLL +.233333 [.090909,.361702]. DINOv3 advantage on this held-reader sample is supported; not universal superiority or direct evidence of its suitability as a differentiable font synthesis objective.
- Shared-frame posthoc ablation changes zero rival orders in all 90 errors, again fails to affect ranking. Credit-only changes 63 pair orderings across 44 wrong trials, actual wrong rank changes in 12. 49 multiring queries, 89 trials with multiring template. No baseline rival cost gaps <=.001. Max shared-frame cost difference .024135. No inference about full runtime parity.

DEV/HOLD difference matters: Phase161 exposed DEV credit-only .923077 exceeded DINOv3 .915385 in point estimate; HOLD .852778 trails .891667 with the stated paired interval. Preserve original model and credit ablation; don't declare either an observer admission.

## Pair and tail support

90 errors on 27/68 identities, 36 observed directed error pairs, 229 distinct directed rivals offered on actual error trials. All 5100 valid trials provide 25500 rival offers across 3325/4556 possible directed pairs; 3289 offered pairs had no observed wrong response and 1231 never offered. Do not infer zero true confusion from either. The six predeclared prominent DEV pairs account for 53/90 HOLD errors and all have observed errors again. Aggregate conditional masses below should not be interpreted as predicted all-trial error counts. In particular fixed rank-softmax top mass .636409 caps predictions for a consistently top-ranked choice.

| Pair (zero-based canonical ID) | Observed | Offers on wrong trials | Offers all valid trials | Frozen elastic mass | Credit-only mass | DINOv3 mass |
|---|---:|---:|---:|---:|---:|---:|
| 2→19 | 9 | 9 | 59 | 5.7277 | 5.7277 | 5.7277 |
| 3→13 | 4 | 4 | 37 | 2.5456 | 2.5456 | 2.5456 |
| 8→16 | 3 | 3 | 38 | 1.9092 | 1.9092 | 1.9092 |
| 16→8 | 12 | 12 | 35 | 7.6369 | 7.6369 | 7.6369 |
| 19→2 | 14 | 14 | 53 | 6.8983 | 8.9097 | 8.9097 |
| 42→56 | 11 | 11 | 41 | 7.0005 | 7.0005 | 7.0005 |

Support strata (descriptive only; no acceptance thresholds introduced):
| Min wrong per target | Targets | Wrong trials | Frozen macro / worst | Credit-only macro / worst | DINOv3 macro / worst |
|---:|---:|---:|---:|---:|---:|
| 1 | 27 | 90 | 0.6603 / 0.0000 | 0.6821 / 0.0000 | 0.7497 / 0.0000 |
| 2 | 15 | 78 | 0.8052 / 0.2500 | 0.8111 / 0.2500 | 0.8828 / 0.5000 |
| 3 | 10 | 68 | 0.8452 / 0.3333 | 0.8542 / 0.2500 | 0.9242 / 0.6667 |
| 5 | 5 | 52 | 0.9571 / 0.9000 | 0.9750 / 0.9000 | 0.9650 / 0.8500 |
| 10 | 4 | 47 | 0.9714 / 0.9107 | 0.9938 / 0.9750 | 0.9938 / 0.9750 |

Largest supported confusions are predicted very well: all five rows with >=5 errors have count-tail rank 1 for all three comparators (uniform .990909; count ranking is offer-conditioned). Exposure-adjusted highest fraction rank is 1 for elastic, credit-only and DINOv3 across four eligible rows when at least two rivals were offered >=5 times on error trials. At >=2 offers, 15 eligible rows/71 rivals, corrected macro/worst rank frozen .788889/0, credit-only .833333/0, DINOv3 .966667/.5, uniform .5/.5. Only one eligible target at >=10 offers. Worst target rank zero for all three overall (single-error rows), but errors are not limited to singletons: full and credit-only worst .25 at >=2 errors, DINOv3 .5. Targets 50→30, 51→40 and 52→64 all rank zero for both elastic variants; DINOv3 also ranks first two zero. Weak tail cannot be solved by a single mean-rank improvement. The adjusted diagnostic is not an estimate of all-pair or absolute error probability.

## Numerical audit

Detected floating accumulation artifacts: analytically constant uniform conditional fraction 1/5 spuriously ranked differently after summation and division. Original predeclared results preserved unmodified. Separate tie_audit.js and tie-audit.json blob d2245735754bf5bfd33b71dd91db1363c69d59de, commit 3e42aa04f35f51205f369ec40b46dbcba10297b7, recompute only aggregate count and opportunity-fraction ranks treating differences <=1e-12*max(1,abs(a),abs(b)) as numerical ties. This is a numerical precision correction, not outcome-driven predictor tuning or changed acceptance. Uniform adjusted rank exactly .5 for every support stratum (11 row-ranks corrected), uniform count-tail unchanged. Corrected elastic count-tail .672531 (raw .674074), credit .688081 (raw .686949); credit adjusted >=2 .833333 (raw .822222). DINOv3 final unchanged. All per-trial scores, probabilities, counts, uncertainty and primary contrasts unchanged. No need to reread raw trials.

## Decision

Meaningful evidence: frozen elastic predicts actual unfamiliar wrong identities above chance/pixels and the correspondence-credit gain replicated directionally, but held-reader DINOv3 advantage, weak sparse tails, no calibrated event probability and selected offers preclude satisfying the user's unseen-family worst-pair requirement. No synthesis. Do not repeat this experiment or reuse HOLD for model selection followed by a supposedly independent test. Next isolate why the elastic feature ownership/readout loses weak but important rivals: inspect exact geometry/correspondence and DINO rank disagreements, distinguish loss of joint spatial arrangement/topology across components and contrast levels from rarity reweighting; design a bounded mechanistic diagnostic with predeclared rival classes and negative fixtures, evaluate on allowed exposed development evidence. Consider a non-oracular uncertainty/choice model that predicts correct-event probability and all offered alternatives, not another temperature adjustment conditioned on actual errors. Existing direct sources first; no new acquisition merely to improve an auxiliary score. Before claiming a new variant transfers, require a genuinely independent family test with coverage and correct task semantics. Separate 1shot_2020 reserve remains untouched for its documented task. Acceptance-v1, negative fixtures, production gates and synthesis pause unchanged.

## Replay

Source bundle contains exact frozen JS source and each SHA. Eight stored shard JSONs plus manifest reconstruct results without new participant retrieval. `node phase162/replay.mjs SOURCE combine /tmp/phase162-results.json` combines committed shards; `node phase162/replay.mjs SOURCE 0 /tmp/phase162-shard0.json` reruns only a specified exposed held-reader shard from a pinned public source checkout. `node phase162/replay.mjs SOURCE tie /tmp/phase162-tie.json` recomputes numerical audit from committed aggregate. Actual connector execution and all outputs recorded; offline wrapper supplied but not executed. No paid compute.
