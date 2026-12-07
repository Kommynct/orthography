# Phase172 — geometry-predicted candidate propensity (completed, not admitted)

Frozen protocol at 63db9db956e3f2d94182097c7a30d0119ab98e41. Reuse only Phase169 DEV; no reserve outcomes. Candidate-wide geometry-derived logit shift, 144 fits across 4 opaque groups, 2 frozen bases, 3 feature sets, all + five family-block fits. Correct target rows excluded and held response columns pooled in training likelihood. All 33 responses and omission predicted. No identity-specific parameter, held-label tuning or new geometry/noise optimization. Six features exactly specified in protocol. Numerical correction only: first run L-BFGS-B terminated abnormal near stationarity (gradient 2.43e-6), changed gtol from 1e-8 to 1e-5 before rerun. All 144 final fits converged, max gradient 1.763e-4 (relative objective stopping permitted), analytic-vs-numeric gradient max 6.63e-8, zero-beta baseline parity 4.44e-16. 

Blocked pooled change from respective frozen baseline (full NLL, wrong NLL, rank; negative losses favorable, positive rank favorable):

| Base+features | Full NLL | Wrong NLL | Rank | Reader 95% interval wrong NLL |
|---|---:|---:|---:|---|
| Credit geometry | -.00539 | +.00446 | -.00168 | [-.01599,.03072] |
| Credit structured | +.03113 | +.10124 | -.02652 | [.05057,.18130] |
| Credit all | +.04584 | +.10929 | -.03151 | [.05850,.18191] |
| Displacement geometry | -.00606 | +.00691 | +.00328 | [-.01529,.02549] |
| Displacement structured | +.03209 | +.08553 | -.02110 | [.04436,.14119] |
| Displacement all | +.03969 | +.09184 | -.01849 | [.05173,.15016] |

Five-family bootstrap wrong NLL intervals geometry-only credit [-.02181,.02253], displacement [-.01712,.02333]; all-feature credit [.07653,.14651], displacement [.04535,.12781]. No independent claim.

Blocked orientation NLL / directional accuracy:

| Model | CC | CU | GC | GU |
|---|---:|---:|---:|---:|
| Credit | .70605/.43667 | .70504/.53378 | .70881/.39310 | .70926/.28302 |
| Credit geometry | .65713/.65974 | .67537/.58108 | .71901/.45517 | .67928/.45283 |
| Credit structured | .68893/.50662 | 1.05930/.37162 | .84044/.49310 | .77060/.42453 |
| Credit all | .66273/.62571 | 1.03362/.35135 | .83839/.48621 | .79660/.45283 |
| Displacement | .68478/.54064 | .77055/.41892 | .70263/.56552 | .78029/.50000 |
| Displacement geometry | .66277/.65217 | .71751/.44595 | .68426/.64138 | .70825/.56604 |
| Displacement structured | .69729/.53308 | 1.05907/.39865 | .75478/.52069 | .80024/.55660 |
| Displacement all | .67134/.61059 | 1.03306/.30405 | .76296/.57241 | .79661/.53774 |

Severe directed errors remain. Observed vs frozen displacement and displacement+geometry expected counts:
- GC ь→ъ 20/29 vs 2.577/2.740; г→т 15/30 vs 2.654/2.688.
- GU п→ц 18/29 vs .807/.831; ш→щ 13/29 vs 4.861/4.974.
- CC ь→ы 12/28 vs .375/.621; б→о 13/27 vs 2.317/.968; ё→е 14/33 vs 1.456 after geometry shift.
- CU з→э 13/29 vs 2.975/2.964; х→ж 8/27 vs .165/.209; з→а 8/29 vs .203/.198.

Geometry-only direction helps partly but does not improve full wrong prediction or severe risk. Structured geometry propensity worsens wrong NLL and rank. Do not promote any variant or repeat blind noise/propensity tuning. Direction-specific identity potential remains a diagnostic only. Keep Phase169 frozen displacement baseline.

Replay after Phases168–171: mkdir -p run172; gzip -dc phase172/propensity.py.gz > run172/propensity.py (repository path relative to root; source extracted into replay working directory). OPENBLAS_NUM_THREADS=1 python run172/propensity.py out ZIP. Source SHA256 824ae14672a146db264fb3e13de51e1b7946faa4a4d5692c7e2f48bd74655c12; compressed SHA256 564797a02b14a4f8fbb92e9edc1e6d2dad5873d407b45300189d5583ec3937fa. results172.json SHA256 1a7928cfeb1bbd1573671f032aab9354073c8b0dc1b0ad0ba8b3d7697245ada3; predictions172.json SHA256 aa1b0c8808e0ce709d03d2fdaaf6e4c255220a1e239fae3c4b8d2dd97738b953. Compact summaries committed; full predictions/results reproducible from source and same acquired archive. No raw records/font bytes committed.

## External blocker

Fresh pretrained comparator needed before concluding representational failure; existing published DINO distances not inference on exact stimuli. Public facebook/dinov2-small model.safetensors https://huggingface.co/facebook/dinov2-small/resolve/main/model.safetensors, 88.2 MB, SHA256 ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1 verified model file page https://huggingface.co/facebook/dinov2-small/blob/main/model.safetensors. Download/DNS blocked in runtime, no cached checkpoint. Config available https://huggingface.co/facebook/dinov2-small/raw/main/config.json. Request this one file from user, not new dataset. PyTorch/safetensors present, transformers/timm absent; verify exact implementation/preprocessing before inference. Do not claim inference until actual weights loaded.

Further external searches: Pelli et al. 2006 26-way trained/artificial alphabets no verified raw response download; Hussaindeen et al. 2023 doi:10.1111/opo.13167 six optotype sets, 20 children x five trials per target, actual matching responses exist but published aggregate confusion only, no public raw trial archive verified, commercial exact artwork uncertain. Auckland optotypes 2018/2019 public artwork, published aggregate rounded matrix/accuracy, no raw trial choices located. Zhang 2007/2010 Chinese/Sloan geometric moments (~110k trials) published aggregates, prior candidate source, no independent raw chosen identity archive verified. Other newly found letter-in-string raw data OSF 9678y familiar Latin, not unseen glyph family; symbol familiarity/recognition tasks old-new or semantic, not exact multiclass. No speculative acquisition or aggregate promotion. Independent actual multiclass family/reader data still mandatory. After pretrained comparison, if no qualifying existing data, freeze prospective collection or obtain author-authorized raw logs (chosen/correct IDs, offer set, exact stimulus, condition, reader ID, lineage). Preserve both reserves and immutable acceptance.