# Phase179 — actual study/review memory (completed, rejected)

Protocol 74b00cc; pre-score freeze 78ba411. Exact Phase176 archive, geometry, reader/family split and Phase178 features. Added all 48 actual review object crops, 33 unique RGB, from screenshots 51/72 and 154/175 in both languages. Verified six objects per screen, no adjacent object in crop pad, 96px masks and 224px RGB at original scale. DINO attention parity .0001373291, duplicates zero. Review galleries restricted to preceding screens; no participant response or correct-label oracle. Gallery for learning unchanged (global scale and stage calibration may change). Duration weights 3s per original view and 20/6 per simultaneous review object assume equal attention, not measured fixation. Feedback learning, retrieval strategy and individual memory remain unresolved. All 24 variants + uniform frozen on 18,792 FIT trials before scoring only already-exposed Greeble DEV (9,504 trials; 7,128 membership, 2,964 errors). No new independent qualification.

Membership: full NLL / conditional wrong NLL / higher rank / absolute wrong L1 per trial / top observed rival retrieval.
| Representation | Gallery/pool | Full | Wrong | Rank | L1 | Tail |
|---|---|---:|---:|---:|---:|---:|
| uniform | — |1.098612|.693147|.500000|.273569|.500000|
| CLS | old min |.969492|.699877|.526653|.139390|.537037|
| CLS | latest min |1.055417|.742480|.483806|.240560|.500000|
| CLS | combined min |.969931|.698140|.531714|.139203|.537037|
| CLS | old pool |1.120785|.734812|.508772|.246080|.527778|
| CLS | combined pool |1.133729|.762498|.485830|.269415|.500000|
| CLS | duration pool |1.136385|.765509|.487517|.272411|.518519|
| mean | old min |.969545|.696135|.528677|.143745|.592593|
| mean | latest min |1.059736|.705413|.507085|.248371|.574074|
| mean | combined min |.970443|.695829|.524629|.145906|.574074|
| mean | old pool |1.210259|.815777|.522942|.324214|.574074|
| mean | combined pool |1.125356|.788344|.520580|.287432|.555556|
| mean | duration pool |1.068559|.760322|.520580|.247724|.555556|
| spatial | old min |.973815|.710351|.495951|.150867|.462963|
| spatial | latest min |1.059135|.726133|.480432|.247868|.537037|
| spatial | combined min |.973978|.710662|.497301|.151220|.481481|
| spatial | old pool |1.013189|.736640|.496626|.195444|.500000|
| spatial | combined pool |1.023405|.754260|.495614|.218946|.500000|
| spatial | duration pool |1.024674|.754593|.495614|.220016|.500000|
| pixel | old min |.992107|.750316|.476046|.179010|.462963|
| pixel | latest min |1.070416|.700114|.494265|.254937|.500000|
| pixel | combined min |.992660|.750486|.479082|.180919|.481481|
| pixel | old pool |1.054359|.795514|.482794|.251629|.500000|
| pixel | combined pool |1.074883|.800870|.479420|.271005|.481481|
| pixel | duration pool |1.076640|.801651|.482119|.272322|.481481|

All four original-min controls reproduced all-trial full/wrong NLL and rank to <1e-5. CLS combined min vs old wrong NLL -.001737 (reader CI [-.004021,.000464], item [-.005166,.001647]); mean -.000306 (reader [-.001998,.001337], item [-.002196,.001849]); spatial +.000311; pixel +.000169. Mean duration pool improves over poor old pool by -.055455 (item [-.095117,-.020198]) but remains far worse than uniform and old min. Pixel latest min improves wrong NLL -.050203 vs old min (item [-.075495,-.028043]) at cost of absolute L1 .254937 vs .179010, predicted accuracy .3661 vs observed .5842. All 24 fail uniform conditional wrong NLL. Item209/choice3 observed 61/132; CLS old/combined min expected 20.229/19.946, mean 26.388/26.696, spatial 24.415/24.240, pixel 42.503/41.810. No absolute worst-pair recovery. Block1 872 errors (18 items); mean old/combined min wrong NLL .683195/.683349; block2 2092 errors (36 items), .701528/.701031. CLS corresponding .683750/.683567 and .706599/.704214. Fixed-prediction reader/item bootstrap inherits Phase176 seed176 4096 draws; only one exposed family/source. No causal proof of perception vs memory.

Decision: discontinue 3D membership as a generator-qualification target. Exact actual review exposures are not a sufficient mechanism; simple aligned ownership/offer competition also rejected (178). Other cognitive explanations remain possible but auxiliary task and exposed families cannot resolve direct glyph qualification. Preserve frozen elastic and DINO representations, all unscored cells and reserves. No synthesis, no acceptance changes.

Replay after Phase178 extraction/features/fit: copy reviews179.py into same directory. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python reviews179.py extract ZIP out WEIGHTS; same prefix python reviews179.py fit ZIP out; verify PRESCORE hashes; same prefix python reviews179.py eval ZIP out. Runtime versions as Phase178. Source matches exact Git blob 9de1f271abfb910579d0fba30d6c502d5bd5c74e. Results179.json SHA256 1bb3cc9c5634b39024d5794443689cfeb80300911ec65ac3fb78090b6bf461e9; full item/reader paired summaries reproducible from raw archive and code, no raw data or weights redistributed.
