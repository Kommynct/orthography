# Phase177 — human wrong-choice reproducibility
Protocol frozen fd59fabe5a0482b4785618cf2b66667f1525f7fb. Already-exposed Phase176 EVAL Greeble cells only. English65 readers predict Spanish67; Spanish67 predict English65. Same item and correct-position keys; language-specific screenshots. For each of 72 items, use all three opposite-group response counts plus .5 each; no geometry, model tuning, new response cells or reserve access. Reused exact Phase176 frozen predictions and metrics; no model selection. All 9504 EVAL choices, 3009 errors; membership 7128/2964, learning 2376/45.

| Cross-language reference | Full NLL | Wrong NLL | Wrong rank | Worst item rank | Top-rival macro |
|---|---:|---:|---:|---:|---:|
| all | .730329 | .672175 | .595879 | .280000 | .955882* |
| membership | .938661 | .673495 | .593623 | .280000 | .962963* |
| English membership | .958938 | .673668 | .588178 | .166667 | .750000 |
| Spanish membership | .918989 | .673311 | .599442 | .333333 | .750000 |
| learning | .105334 | .585216 | .744444 | .500000 | .928571* |

Membership empirical minus uniform: wrong NLL -.019652, reader-cluster interval [-.032986,-.006610], item interval [-.037261,-.001862]; wrong rank +.093623, reader [.075124,.113047], item [.061038,.123909].
Empirical minus elastic: wrong NLL -.039245, reader [-.054930,-.023815], item [-.072365,-.013488]; rank +.072706, reader [.047378,.098576], item [.028018,.122416].
Empirical minus RGB mean: wrong NLL -.022639, reader [-.036378,-.009550], item [-.037719,-.006894]; rank +.064946, reader [.039878,.089546], item [.026708,.105533].
English membership empirical vs uniform rank +.088178, item [.055058,.120351]; Spanish +.099442, item [.063645,.124914]. Opposite-group reference reproduces systematic conditional preferences but effect is modest, not perfect individual-level predictability. Fixed reference predictions and two reciprocal directions; bootstrap conditions on fitted references and same family, does not include reference refit uncertainty, mutual dependence or independent-family generalization. Learning has only 45 errors, not reliable for generalization.

*Important pooling caveat:* reciprocal references use one group's outcomes to predict the other. Pooling both directions by item nearly reconstructs total observed counts; pooled item/rival L1 .006616 and tail rank .962963 for membership are not meaningful held-group calibration evidence. Use direction-specific membership L1 .105498 English and .108570 Spanish and tail rank .75 each. English item189/option1 observed22/65 vs expected12.81; Spanish item162/option2 observed20/67 vs11.59. Cross-language empirical reference is diagnostic, not an unseen-item/family observer or a theoretical ceiling.

Phase176 full-choice success does not imply wrong-choice success. Empirical references beat all frozen representation models on membership wrong NLL/rank without selecting models from EVAL. This establishes missing systematic signal, not its mechanism: set memory, review/viewpoint effects, shape/feature ownership and decision strategy remain confounded. 3D membership is not glyph identity. Do not simply optimize this exposed family or substitute 3AFC membership for glyph qualification. Preserve elastic and DINO as competing components; next isolate task-conditioned recognition versus pairwise similarity using existing development evidence, freeze a principled model before further independent scoring. Independent actual glyph confusion remains required.

Replay from Phase176 completed out: OPENBLAS_NUM_THREADS=1 python reference177.py /path/24395098.zip out . Exact source SHA256 a3c7d78b5f5cbba44e526bf1bbe2d7b1d68972e32066b30ad361f9af82f8ea89, Git blob f03dce6b813d1b4791cccef3c009f565d614e7a8; reference177.json SHA256 3541d4434bd119336f179decdee63a14b5293a08851ee25dab8efe00f75850c3, 2151114 bytes. Full subgroup/item metrics reproducible. No unscored outcomes consumed; earlier reserves and acceptance-v1 unchanged. No synthesis.
