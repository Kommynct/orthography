# Phase145 — rival-conditioned learned evidence, partial success

No new human evidence or datasets. Phase119 and acceptance-v1 unchanged; no observer, solver or candidate admission. No new alphabet. All outcomes below are retrospective on the already exposed Phase142 family/reader splits (780 held-any, 60 both-held).

| Model | Held-any NLL | Both-held NLL |
|---|---:|---:|
| Phase142 structural (exact cache and likelihood) | 1.739616 | 1.767284 |
| Symmetric partial transport (first fit, preprocessing/ridge differ) | 2.415329 | 2.947593 |
| Directional/ownership (first fit) | 2.414128 | 2.945654 |
| Phase142 backbone + arc capacity | 1.767808 | 1.838462 |
| Phase142 backbone + arc local | 1.661906 | 1.716102 |
| Integrated coarse continuous + arc evidence | 2.065549 | 2.407533 |
| Render-only tangent trace + local evidence | 1.935522 | 2.026354 |

The first transport fit has different ridge convention and native rasterization; not directly comparable to the reproduced Phase142 baseline. Corrected arc model uses the exact Phase142 likelihood, features and split; cal-selected structure_arc_local NLL 1.785669 vs structural 1.844084. Positive local features are set-relative rather than intrinsic salience; nearest correspondence is not exclusive, and the capacity variant is worse. Rendered tracing loses outline specificity. Do not optimize failed transport or tangent-trace scores. Integrate robust arc extraction from actual contrast observations, with separate physical/structural and ownership guards; actual signed and free-cubic geometry invocation still pending at end of this phase.

Exact executed code and all frozen/retrospective aggregate JSON in evidence.tar.xz, 15268 bytes, SHA256 35ec247e2d633698d82279a1530fc1e96d0343349ca9322c9b8753436aa0f147, Git blob 168e139cec4f5c35f792929189f107db5e85bf89. No raw participant data redistributed. Extract archive at repository root, also extract Phase142 evidence.tar.xz into phase142/ for readout.py. Original source archive One_shot_drawing_task.zip is already supplied; SHA256 in Phase142 protocol. Reproduce (single BLAS thread):

    python -m phase145.fit SOURCE.zip /tmp/features.npy /tmp/phase145
    python phase142/readout.py SOURCE.zip /tmp/shape_cache.npz fit /tmp/shape_frozen.json
    python -m phase145.fit_arc SOURCE.zip /tmp/shape_cache.npz /tmp/features.npy /tmp/arc.npy /tmp/phase145-arc
    python -m phase145.fit_rendered SOURCE.zip /tmp/rendered.npy /tmp/phase145-rendered

Phase146 begins actual coarea render-conditioned and solver integration. Do not repeat Phase145 fits or acquire more data. Untouched 1shot reserve remains unscored.
