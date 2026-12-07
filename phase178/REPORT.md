# Phase178 — task-conditioned gallery/readout contrasts (completed, rejected)

Protocol frozen [51dea54](https://github.com/Kommynct/orthography/commit/51dea544ac940d2690071a8be8c35890e3a87226); exact source and predictions frozen before already-exposed DEV scoring [e7c93a1](https://github.com/Kommynct/orthography/commit/e7c93a15699aee239e4748cbecd4209563ee7b51). Same Phase176 crop geometry, archive and reader/family split; Ziggerins FIT 261/18,792, Greebles DEV 132/9,504, membership 7,128/2,964 errors, learning 2,376/45. No unscored responses, reserves, negative fixtures or acceptance changes. Geometry/raster SHA256 exactly match Phase176; 884 unique RGB DINO inputs, seven bounded chunks. Attention explicit vs SDPA max .0001888275, duplicates 0, every feature norm error <1e-6; all exact checkpoint tensors accounted. Choice/patch permutation parity 1e-12. Official-library parity still unavailable. Phase176 score.py SHA256 exactly matched. RGB baseline metrics reproduce within 1e-5. No elastic replay in this phase; its Phase176 frozen aggregates retained as reference, not paired. No new independent validation.

Aligned normalized patch cost, gallery occupancy vs equal mixture with normalized interidentity patch specificity, local offer softmax temperature .18539157509803772 from 344394 positive FIT foreground patch comparisons. Independent versus offer-competitive local scores; min vs normalized softmin pool. For each representation/stage, select non-min pool temperature from .25,1,4 times FIT median positive per-view costs; stage-specific outer temperature/lapse from original grids using full FIT NLL. Min retained separately. Fit-only; report all model classes, no EVAL model selection. Gallery includes original study views only; review/feedback exposures omitted, positional alignment not coherent part ownership. These are mechanistic contrasts, not verified generative likelihoods.

Membership results (full NLL, conditional wrong NLL, higher rank, absolute wrong-count L1/trial, top observed rival retrieval):
| Model | Full | Wrong | Rank | L1 | Tail |
|---|---:|---:|---:|---:|---:|
| uniform |1.098612|.693147|.500000|.273569|.500000|
| elastic (176, wrong endpoints) |—|.71274|.52092|—|—|
| CLS min |.969492|.699877|.526653|.139390|.537037|
| CLS pool |1.120785|.734812|.508772|.246080|.527778|
| mean min |.969545|.696135|.528677|.143745|.592593|
| mean pool |1.210259|.815777|.522942|.324214|.574074|
| spatial min |.973815|.710351|.495951|.150867|.462963|
| spatial pool |1.013189|.736640|.496626|.195444|.500000|
| foreground min |.968693|.703487|.505061|.140174|.518519|
| foreground pool |1.001597|.699460|.545209|.192417|.574074|
| specificity min |.971976|.704544|.499325|.142809|.518519|
| specificity pool |.987448|.697791|.543522|.173574|.537037|
| foreground competition min |1.032262|.770482|.494602|.211379|.481481|
| foreground competition pool |1.050757|.762188|.543185|.239115|.592593|
| specificity competition min |1.040220|.770830|.499325|.211333|.481481|
| specificity competition pool |1.043191|.768970|.544872|.233177|.611111|

Foreground pool vs foreground min wrong NLL -.004027 (reader CI [-.012625,.004590], item [-.020128,.011720]), rank +.040148 (reader [.015155,.064578], item [-.009798,.095495]). Specificity pool vs foreground pool wrong NLL -.001669 (item [-.005546,.001849]); rank -.001687. Local pooling vs uniform rank gains .045209/.043522 (item intervals [.011030,.079575]/[.008598,.078711]) but wrong NLL increases .006313/.004644 and absolute calibration worsens. Foreground competition min vs foreground min wrong NLL +.066995 (reader [.052850,.081688], item [.030975,.111254]); specificity competition pool vs specificity pool +.071179 (reader [.058879,.084125], item [.036749,.109495]). Bootstrap fixed predictions seed176 4096, conditional on one exposed family/source. Item209/option3 observed 61/132 (.46212), expected elastic44.75, RGB mean26.388, foreground min21.355/pool31.229, specificity min19.015/pool28.968, foreground competitive min12.480/pool19.503, specificity competitive min12.006/pool18.163; all seriously underpredict. Human membership correct .58418, foreground pool .452121/specificity pool .480879, specificity competition min .685952. Pooled rank not qualification.

All-trial full/wrong NLL/rank for CLS min .761467/.699842/.526753, mean min .760328/.696486/.530409, spatial min .758896/.710094/.496012; Phase176 parity. No model improves conditional wrong NLL over uniform in all or membership. Learning has only 45 errors. Do not infer causal separation from these contrasts. Reject simple aligned-patch specificity and local offer competition; softmin pooling not sufficient. Preserve competing elastic/DINO baselines. Next examine actual intervening 20s review exposures and study/feedback semantics without opening any additional response partitions; do not optimize exposed results for acceptance. Independent direct glyph evidence still absent.

Replay: extract phase176/source.tar.gz and phase173/source.tar.gz. Copy Phase178 features178.py/experiment178.py into the Phase176 directory, alongside geometry.py/score.py and Phase173 run173/inference.py (or set PYTHONPATH to run173). Run Phase176 geometry.py ZIP out; for start,stop = 0,128;128,256;256,384;384,512;512,640;640,768;768,884 run OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python features178.py out WEIGHTS start stop. Then OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python experiment178.py fit ZIP out; verify FREEZE.json and run same command eval instead of fit. NumPy2.3.5 SciPy1.17.0 Torch2.10.0+cpu Pillow12.3.0 safetensors0.7.0. Exact local source blobs ee3238dd8df316652ff296dc81bc450521771e5b and bb91295da7c3c4e7eb111e86cd9c31e489fc000e verified in Git. Freeze SHA256 28aeb5b64de505b5b2f863924cf7e822d28de915b6782ee9b4529445d0a68c61, results178.json d51ebd07160971625da750d9a9c86df14ef70a20c8829da44e97967ac0b93869 (1757491 bytes). Full reader/item results reproducible; no raw data/weights redistributed. No synthesis.
