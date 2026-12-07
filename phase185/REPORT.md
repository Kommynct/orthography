# Phase185 — frozen elastic replay on direct glyph responses

Completed exposed development, no new data or admission. Phase184 local-loss rejected. Phase161 elastic_replay.js copied byte-identically (Git 5bd3c9f67d9aa075075f073f8a8e9e35918d7f39); frozen fit fields band,scale,kinds.elastic_only,best.elastic_only from Phase161 INPUTS.json (ba5be6969485d42a19d434b3fc257da24de4e34e), no inner fitting. Node22.16.0; all 2704 ordered costs computed, four 676-pair caches. Same Phase181 pooled six readers/46 valid rows/11316 trials/4313 wrong. Exact area-integration 224→96 mass conservation <1e-14; common max across both alphabets per clean/blur representation, no identity crop or shift. S=4 and extra frozen optical filter retained, approximate geometry and scale transfer. Blur is primary actual-stimulus proxy; clean not actual filtered stimulus. All model classes frozen pre-score, no acceptance selection. Cost row-relative scale median positive off-diagonal. Blurred Latin cost has two negative off-diagonal margins, not clamped; clean margins nonnegative. Blur cost and gcost numerically identical here (severe blur destroys separate ring structure). Fit-only temperature/lapse and blend weight selection, same Phase184 intact DINO predictions.

Full NLL / wrong NLL / wrong rank / absolute wrong L1 / orientation NLL:
| Class | Latin FIT→Braille | Braille FIT→Latin |
|---|---|---|
| clean cost |2.679616/3.711376/.567072/.838552/.693009|1.982145/3.218876/.501916/.431822/.693147|
| clean gcost |2.668871/3.708867/.563729/.836406/.693023|1.982145/3.218876/.501916/.431822/.693147|
| clean credit |2.679952/3.709535/.569682/.837971/.693301|1.982145/3.218876/.507796/.431822/.693147|
| blur cost |1.736154/2.937767/.735248/.379288/.718293|1.948948/3.069036/.749650/.463020/.830778|
| blur gcost |same|same|
| blur credit |1.772473/3.109166/.718825/.398125/.696009|1.858889/2.966280/.738800/.358418/.697897|
| DINO |1.678630/2.871504/.738300/.339320/.696482|1.780661/2.818932/.755197/.349135/.709724|
| clean blend |1.775898/2.961623/.717736/.431800/.691333|1.771412/2.822137/.755197/.343849/.707165|
| blur blend |1.643881/2.771436/.766477/.316155/.691861|1.802739/2.850038/.764700/.377921/.773491|

Fits: clean cost/gcost/credit Latin t=.16,l=.35, Braille t=.01,l=.35 (nearly uniform wrong predictions; tiny numerical rank distinctions are not substantive). Blur cost/gcost t=.16 both, lapses .2/.1; credit t=.08 both, lapses .35/.2. DINO sigma=.25,l=.1 both. Clean blend elastic weight .25 both, blur .25 Latin FIT/.5 Braille FIT. Blur cost positive scales Latin .2608405817100684/Braille .17041030978132082, credit .2152571761901536/.11964905173013736. Clean cost scales 10.032808157648475/3.1225339312819083, gcost 10.032808157648475/3.1359178080321417, credit 7.570254445990447/3.094039814068901.

Braille U→V actual54/246, expected DINO24.29694, blur cost27.48944, blur blend25.09506; elastic's largest miss K→L35 vs1.93474. Latin M→U actual61/246, expected DINO2.89205, blur cost2.37484, blur blend2.63345. Latin Q→O actual65, expected DINO20.18893, blur cost10.82494, blur blend15.50694. Orientation worsens substantially on Latin under blend. Hybrid improves Braille average and both rank endpoints, but fails consistent likelihood/calibration and directed tails. Preserve complementary observers, no fixed blend selected for admission; no causal perceptual mechanism established. No reader-independent evidence, no reserve access, no generator work.

Replay: exact scripts prep185.py, replay185.cjs, score185.py verified Git blobs in commits 83902f2,9b6d9fc,f8b8064. Copy pinned phase161/elastic_replay.js to phase185; construct fit.json from prior INPUTS.json fit fields in order band,scale,kinds:{elastic_only},best:{elastic_only}, compact JSON newline. Phase181 and184 replay per their reports. OPENBLAS_NUM_THREADS=1 python phase185/prep185.py; node phase185/replay185.cjs with each blur_latin,blur_braille,clean_latin,clean_braille; OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python phase185/score185.py. Verify PRESCORE hashes. Complete JSON SHA256 483a3d6ea79dfcaab00c2b91e05164ddadd7cdbfc9e7bc5406fd788065730ca6, reproducible from source. Exact full JSON not separately committed, rounded full table and tails above. No acceptance change.

Decision: Phase183 is a negative fixture, not evidence against the actual Phase182 likelihood as a synthesis objective (that objective was not used). Never use normalized DINO separation alone again. Phase184/185 did not recover the missing human worst-pair mechanism. Coherent registration remains a bounded developmental test, but independent exact-display human wrong-identity/absolute-risk evidence is the actual admission blocker. Do not generate another alphabet prematurely or spend reserves.
