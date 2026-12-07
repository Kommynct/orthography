# Phase120 — direct behavioral evidence acquisition

Phase119 remains authoritative. This is a prospective acquisition and comparison protocol, not observer admission or a new synthesis objective.

## Verified prior acquisitions

Original library archives recovered; byte size and SHA-256 agree with the frozen source_manifest.json. No raw participant rows republished.

- Cutler et al., Vision Research (2024), OSF d4yue, 2216168 bytes, SHA256 8ff71f2aec0a0926c5b38a384b6bcc1359b01a145f3720ddce7dc94b54f9c495. New4Crowd.c and nested trial data provide the presented five-character sequence, selected target index and single reported letter. QuickDraw CharWidth centering and adjustable font size/spacing are documented, but exact raster reconstruction is not established. Eye movement and invalid-response handling must follow the original analysis. This is partial report, not full-string joint errors. Historical Phase51 likelihood results remain development evidence.
- Lally et al., OSF p4q9u, 968856 bytes, SHA256 b9fd04cd9b04b266422694954e8edf66723493c6612287a1b82e473127d078b4. Trial CSV includes subject, exposure, item, orthographic status, visual overlap, accuracy and RT. Forced-choice accuracy is not a free-response confusion matrix. Do not infer which glyph was perceived from incorrect binary choices.
- Janini et al., doi:10.1371/journal.pcbi.1010522, OSF 8s3vy: previously acquired and analyzed; visual search and binary categorization only. Auxiliary transfer evidence, not a new independent learned-identification dataset.
- Pelli et al., doi:10.1016/j.visres.2006.04.023: identification of natural/artificial alphabets in noise; isolated identification proficiency after practice does not imply learned string span. No raw data link verified.
- Coates, Bernard and Chung, "Feature contingencies when reading letter strings", PMC7781227: full-report trigram responses support feature migration, doubling, and merging. No raw response archive link verified. Published conditional aggregates may independently falsify models, but cannot reconstruct joint trial counts.
- Schubert, dissertation, Johns Hopkins handle 1774.2/37937, study 2: mixed letter-digit strings, delayed typed report. Relevant to independent digit and joint alphanumeric checks. Exact source stimuli and raw records not located.
- Testolin et al.: computational learning models are not behavioral measurements.

## Next acquisition, before viewing response values

Taylor et al., doi:10.1177/0956797620968790, OSF rtx5j: author explicitly supplies materials, instructions, trial data and analysis scripts, using two artificial scripts with four-symbol words. Determine whether exact visual stimuli and transcribed individual responses exist, versus binary word accuracy. Do not infer individual letter identification from whole-word accuracy or semantic marking.
OSF 643b2 (article PII S0010945223002848): cross-script crowding, verify target, choice set, condition, source geometry and study linkage.
OSF bx8h3 (doi:10.1038/s41598-024-66832-1): letter/symbol crowding, verify population, task and actual recorded response.
The initial acquisition enumerates project and component metadata, paths, sizes, hashes where provided, and license. It does not acquire participant values, execute third-party code, or assert suitability. Only then select exact files; preserve source digests, stimuli, measurement units, timing, eccentricity, fixation and calibration, spacing, exposure/training stage, response alphabet, chance level, exclusion rules and task type. Never combine incomparable likelihoods.

## Prospective modeling rules

1. Freeze source, stimulus family and reader partitions before opening held-out response values. Hold out entire unrelated scripts/design families (all variants and training stages together) for generalization. Within an evaluation alphabet, allow only its designated adaptation readers/stimulus exposures into the adaptation fit; keep evaluation readers and trials separate. Previously analyzed sources remain development-only, even if re-split. If only one independent novel family is available, report exploratory within-family results rather than claim transfer.
2. Compare a human-calibrated fixed evidence-to-choice model with the same evidence and a limited, regularized alphabet-specific readout, trained only on designated human responses. No synthetic glyph labels as human observations. Select regularization on development families/readers, never evaluation readers. Estimate proper multinomial log likelihood, probability calibration, rival confusion residuals, worst identities and digit errors where measured, uncertainty clustered by reader and family. Forced-choice, free report, partial report, full report and text reading retain their own observation models and scores.
3. For full-report data, compare joint conditional sequence likelihood against independent per-position prediction on identical observations, with omissions, positional migration and order handled as observed. Do not condition on unobserved correct slots. No independent marginals manufactured from aggregate accuracies. If response alphabet or geometry is unknown, use only supported aggregate checks and explicitly withhold pixel-to-human transfer claims.
4. Resolve consequential disagreement on frozen families, or design a short targeted human comparison after finding a concrete candidate-model disagreement. No new synthesis objective or admission from metadata, fits on development families, or arbitrary machine classification. Acceptance unchanged.
