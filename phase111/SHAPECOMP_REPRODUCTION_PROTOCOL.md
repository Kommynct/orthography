# Phase111 ShapeComp reproduction and transfer protocol

Predeclare analysis before reading selectively acquired reference data/model. No acceptance threshold or synthesis admission change.

## Published reference

Morgenstern et al. 2021, DOI 10.1371/journal.pcbi.1008981 (especially Fig 8, 9 and Methods). Distinguish full 109-descriptor ShapeComp from its learned approximators. KerNet2 is the original 40x40 binary-image to 22D network. Paper Fig 8 correlation r=.91 compares KerNet2 pair distances across 1000 unseen shapes to full ShapeComp, not human judgment directly. Fig 9 circular set reports r=.78 against human pair distances; use original set and measurements, not manually redrawn examples. Fig 5B ratings and full ShapeComp coordinates are a different experiment (250 pairs). Do not claim that reproducing a stored correlation is network parity or human transfer.

## Source and implementation

Verify the published model JSON/H5 and exact original MATLAB input transformation, image polarity, coordinate orientation, scaling/centering/resampling and output layer. Retain source provenance, member CRC, SHA256, and acquisition reference. Use original weights without retraining; no GAN. If license for weights is unspecified, fetch into transient runtime only and retain derived numerical evidence, no committed raw weights. Use installed HDF5 reader and supported Keras/Torch where available; no arbitrary external code execution or loading pickled objects. Record exact dependency versions and original layer configuration; reject unsupported layers rather than substitute. If port necessary, compare layer/output tensors using separate implementation or original published numerical outputs on the same inputs, with numerical discrepancy reported; do not set an empirical recognition threshold from reference.

## Tests, ordered

1. Audit reference files/field names and original analysis scripts; independently compute the exact published Figure 8 distance correlations and Figure 5B human correlations where data support them. Separate stored-reference reproduction from running a model.
2. Run KerNet2 unmodified on exact original inputs. Compare actual 22D outputs or pair distances to stored KerNet2 values (if original stimuli and reference correspondence available). If data contain only stored distances or if the input preprocessor is unavailable, label parity incomplete. Preserve measured differences, including failures.
3. Compare to independent empirical shape datasets (Demiralp ten-symbol five tasks already retained, Huang SCI, Baker contour discrimination, and Li circular shape set if exact stimuli/measurements available). Separate Pearson/Spearman, within-family and held-out-family results, and human triplet choice prediction; no fitted monotone transformation before rank tests, no tuning to a historical glyph.
4. Domain stress tests: binary cross versus nearby outline, open/closed loop, counter-preserving and disconnected controls, rotations/reflections, scale/translation, close native pixel renders and repeated irregular blobs. Apply the actual upstream preprocessing first. Record any collision or information removal (e.g. a filled hole or discarded satellite); if arbitrary filled glyph topology is lost, restrict original ShapeComp to a diagnostic channel and test a direct raster input separately as an unvalidated out-of-domain use, not a silent replacement. Check set-conditioned nearest rivals and all unique pair distances (630 at 36 identities), and later context competitors using physical/crowding observers. No cross/line family quota or per-glyph salience score.
5. Validate against frozen negative/conventional controls only after upstream parity and independent human-shape results are examined. Report worst pair/identity and systematic residuals, not merely average distance. ShapeComp alone cannot certify recognition under crowding, identify learned spelling, or prove reading fluency.

Only after independently reviewed observer and solver gates pass can joint empty-program synthesis proceed.
