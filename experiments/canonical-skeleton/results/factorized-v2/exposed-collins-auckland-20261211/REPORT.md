# Factorized observer v2: real exposed Collins choices + source-only Auckland transfer

**EXPOSED DEVELOPMENT ONLY — NOT INDEPENDENT HUMAN QUALIFICATION.** Synthesis remains stopped. Human Collins responses are one previously exposed nine-shape family; Auckland human responses were not used or scored. The original frozen v1 and all Phase186 acceptance requirements remain intact.

Reproduced with [public GitHub Actions run 48845704968](https://github.com/Kommynct/orthography/actions/runs/48845704968) from commit [07ce4780e2730f3f4493f5091ea523877766f9f1](https://github.com/Kommynct/orthography/commit/07ce4780e2730f3f4493f5091ea523877766f9f1); **11 tests passed**, hashed existing Python/NumPy/SciPy/Pillow dependencies. Exact output JSON preserved here.

## Collins 2024 leave-one-reader-out human comparison (11 readers)

Eleven readers, 15,840 presentations, 15,679 recorded choices, 8,732 incorrect, 161 omitted. Each fold fits on other ten readers, evaluating held-out selected responses. The 128px shapes are **hypothetical reconstructions**, not real deployed stimulus files.

| Model | Full-choice NLL | Conditional wrong-choice NLL | Brier | Absolute wrong MAE (reader×target) | Top-10 directed recall | Asymmetry sign |
|---|---:|---:|---:|---:|---:|---:|
| v1 optical + response prior (frozen) | 1.7207 | 1.8617 | 0.7407 | 0.1441 | 90% | 80.0% |
| v2 factorized | 1.6959 | 1.8049 | 0.7461 | 0.1505 | 90% | 71.4% |
| same v2 risk, uniform wrong rival | 1.8488 | 2.0794 | 0.7672 | 0.1505 | 10% | 37.1% |

Paired whole-reader bootstrap (2500 deterministic resamples) for v2 minus v1 full-choice NLL: **[-0.0372, -0.0124]**; wrong-choice NLL: **[-0.0780, -0.0333]**. Bootstrap uncertainty is across 11 readers **in one exposed shape family**, not independent shapes.

v2 improves both NLLs, but **worsens Brier, absolute wrong-count MAE, top-ten count coverage and asymmetry sign**. It cannot replace v1 under the immutable requirements. Largest observed asymmetry O1S2→O2S2 **476**, reverse **202** of 1760. V2 estimates forward **284.9200**, reverse **264.1500**; v1 estimates forward **434.6100**, reverse **264.0000**. The v2 wrong-guess fit hits zero on all eleven folds; this is *not* evidence of zero guessing in other families.

## Auckland original-vector transfer (no Auckland human outcome scoring)

Collins calibration is the *arithmetic mean* of the eleven exposed v2 held-reader fits: intercept 0.9977, error slope 7.0297, rival temperature 1.3342, wrong-guess 0.0000. These parameters are transferred without Auckland calibration.

| Vector renderer | v1 largest wrong rival | v2 largest wrong rival | v2 mean normalized wrong entropy | v2 mean absolute error *hypothesis* |
|---:|---:|---:|---:|---:|
| 64px | 0.1193 | 0.1976 | 0.9808 | 0.0359 |
| 128px | 0.1149 | 0.1925 | 0.9834 | 0.0243 |
| 256px | 0.1144 | 0.1871 | 0.9852 | 0.0214 |

At 128px the dominant rival conditional share rises from 0.1149 to 0.1925, yet entropy 0.9834 remains close to uniform (=1). A previously *illustrative* temperature=6 model reached 57.97% share, but that was **not the Collins-calibrated model**. The actual Collins-fitted rival temperature is around 1.33, and its absolute error hypothesis ≈2.43% cannot be scored without original display size/contrast, exposures and human choices. Avoid calibration transfer claims.

## Unresolved

- Original Collins display pixels, Auckland deployed pixels, relative retinal size/contrast, across-family calibrated error/choice mechanisms.
- V2 has no general source-only asymmetric decision prior; directional worst pairs and reader-level variation remain poor.
- Existing exposed family result does not admit an observer; no unseen independent visual family scored.
- Authentic new multiway human target→chosen records and independently registered glyph stimuli remain unavailable; preserve protected reserves.
