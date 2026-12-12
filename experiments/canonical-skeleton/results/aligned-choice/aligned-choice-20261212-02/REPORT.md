# Frozen matched-backbone category-choice result — development only

Run [49015929603](https://github.com/Kommynct/orthography/actions/runs/49015929603), archive b719bee0bce443dd5aad838a27cb8959aab5b29a, metrics Git blob 65950aa3e2b9992eeb30620106bba3c3f356d847, results.json SHA256 72c43165368031b9be799e32c10bc740f37d3799f88841be82b136dc7e9ca78d. Four prediction NPZ SHA256 values match archived job log. 14 regression tests passed. Prior attempt rejected undocumented token; pinned author analysis documents lowercase na as noncategory. Only this parser repair was made; no new inference, geometry, split, metric or threshold changes. Successful execution, scientific admission FAIL in all domains. All folds DEVELOPMENT EXPOSED.

| Domain | Opportunities | Wrong choices | Missing | DreamSim full NLL | DINOv2 full NLL | Optical full NLL | Target prior full NLL |
|---|---:|---:|---:|---:|---:|---:|---:|
| Edge | 1600 | 172 | 34 | 2.526715 | 2.363193 | 2.653707 | .795872 |
| Silhouette | 1600 | 373 | 22 | 1.798540 | 1.493498 | 2.581175 | 1.230277 |
| Sketch | 5600 | 429 | 40 | 1.702871 | 1.214865 | 2.802473 | .712892 |

| Domain | Actual wrong | DreamSim wrong | DINOv2 wrong | DreamSim wrong NLL | DINOv2 wrong NLL | DreamSim max directed | DINOv2 max directed | DreamSim / DINOv2 severe recall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Edge | .107500 | .736379 | .705974 | 3.332991 | 3.472406 | .588402 | .811668 | 5/24 vs 5/24 |
| Silhouette | .233125 | .624216 | .517119 | 2.657504 | 2.699526 | .453873 | .411283 | 6/24 vs 11/24 |
| Sketch | .076607 | .636997 | .479301 | 2.327274 | 2.125314 | .306025 | .311681 | 11/24 vs 11/24 |

Full NLL paired reader-group 95% intervals DreamSim minus DINOv2: edge [.126475,.209321], silhouette [.250679,.363630], sketch [.462568,.508033]. Wrong-choice NLL differences edge and silhouette uncertain; sketch [.150630,.253825] worse. No lead admission passes. Same family ancestry and unverified cross-study reader linkage remain. Target prior is an oracle category comparator, not image-computable identification; it is nonetheless a strong reminder that scalar distances to cross-family prototypes do not calibrate category choices. Do not infer that every local or human-trained representation fails; only this frozen global CLS prototype procedure tested. Do not optimize against these exposed domains or claim independent learned-glyph evidence. Prior failures retained.

Next: certify fresh learning source schemas, then distinguish learned sensory representation/structural correspondence from task-specific retrieval and feedback. A new experiment must use genuine new source families, frozen predictions, and task-appropriate likelihood. No synthesis or reserve access.
