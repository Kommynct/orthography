# H110-graph: development protocol v1

Fixed-registration structural correspondence first; global registration search and perceptual calibration are separate unresolved tasks. Never equate shared medial length with optical or human confusion. No synthesis, gate promotion, or threshold fitting.

## Predeclared development cases
- Identical straight and bent paths with arbitrarily inserted collinear vertices and changed vertex/edge order: full directional path coverage, no structural discrepancy.
- A branch attached to the interior of a path versus the original path: full original path retained, added branch unmatched; degree change recorded at the corresponding point.
- Crossing independent paths versus a connected four-port junction: matching cannot claim all four ports under one injective vertex correspondence.
- Identical motifs under inconsistent local transformations: not full coverage under one fixed registration.
- A tiny unmatched branch must be visible in the directional residual, never rounded into identity.
- Pure cycles, junction-attached cycles, parallel routes, absent graphs, and exact transformations: test explicit handling, no missing-evidence reward.

## Held-out evaluation, frozen before observer fitting
Use the distinct family mechanisms in the independently authored fixture file to be committed before observer code: loop with migrated spur, detached versus attached loop, two junctions sharing a trunk versus coincident disconnected paths, repeated motif arrangements, cycle subdivisions and short offshoots. Distinct construction mechanisms from development, not merely another random seed. Also run existing ci/fixture_contract.py's development seed 110001 and holdout seed 110002 with 32 families each, checking disjointness, treating exact structural equality only as the oracle. Keep exact predictions, misses and direction residuals. No tuning on holdout; a failure requires a new held-out split.

## Native controls
Use all 36 alphanumerics from each available exact conventional control in phase107/outline_controls.py. At minimum inspect graph topology at boundary spacing 0.175, 0.35, 0.7 cell units; compare component count and cycle rank to native polygon topology (necessary conditions only). Test registered self-copies, extraction spacing changes and actual rotated/reflected extraction separately from transformed graph inputs. Predeclare tolerances 0, .025, .05, .10 of normalized outline diameter for fixed-registration comparison; report raw values rather than choose a classification threshold. Conventional different glyphs are not labeled perceptual negatives by fiat; specificity and held-out human-relevant comparison remain unresolved until independently reviewed.

## Falsification and scope
A single exact invariant failure or fully matched incompatible incidence falsifies the structural core. Extraction instability, absent paths, ambiguous alignment, or solver nonoptimality must be explicit, not scored as distinction. Shared path length is neither conserved ink nor calibrated perceptual evidence. Report both directional coverage and per-path residuals, mapped degrees, exact topology discrepancies, and failures. Do not promote observer after toy results or partial control measurements. New methods require native/export and runtime parity before eligible use.
