# Phase157 — matched cross-script conditional confusion diagnostic

Synthesis remains paused. No new human data, no independent 1shot response access, no gate or acceptance-v1 change. Protocol frozen at 6f2d29b5755615f0d0c021baececfa8da56880d4 before new diagnostic fitting. All behavioral outcomes previously exposed. Objective is to determine whether the paired G/H data can isolate a geometry contribution, not to treat spoken reports as pure visual errors.

## Exact conditional comparison

Reused Phase156 actual-cell geometry and original Rastle Exp2 data. Original archive SHA256 1c2a6178c84fb574fd62ee67ec49a210b9266a8602125a63e4df68159b939d95. Table SHA256 52716d938994f4eecceca4aa288cd52d66100731db15da037cdf79b7ca860940. Geometry JSON SHA256 278017efed0384bad9c1e85dade2bf20a0cb966e88d402134f1ec1c4ec012604.

Condition on each reader/session/position/target stratum's number of wrong responses in each script and pooled counts of each rival. Exact conditional likelihood sums over all feasible allocations of rival counts to G/H. Under a conditional multinomial count model, a shared arbitrary target/rival label intercept and script-specific row intercept cancel algebraically. This is not a proof of independent perceptual processes or conditional independence of observed responses. Script-specific training, differing words and marker, motor/speech and other context effects remain. Reader-level clustering retained; no family-generalization confidence.

24 paired readers, 39,936 records, valid CVC G 18,842/H 18,818, in-role wrong slot counts 7,049/6,282. Primary 2,384 error-containing groups, 1,671 one-script only, 24 both scripts but one rival only, 689 informative groups with 6,357 wrong slot responses. 39,659 feasible allocations in total, max 1,146. Stricter reader/session/position/identical-word grouping has 6,952 error-containing groups, all one-script only. Verified each reader learned two disjoint 24-word sets; zero common words within reader. Word-matched endpoint explicitly untested, not a pass.

12 disjoint held reader/target blocks (3 balanced reader folds x 4 balanced within-role target folds; labels represented by stable indices in the explicit role alphabet when hashing). Fit each feature with nonnegative coefficients and fixed ridge .1, no evaluation label tuning. Exclude same reader group and same target fold from training, but rival shapes may be seen; not held-family/source. Exact fixture checks allocation normalization, cancellation of shared arbitrary pair and script-row bias, permutation, analytic gradient. Every fold and model reported.

| Model | Held mean null-relative conditional allocation NLL gain | Reader bootstrap quantiles 2.5%, 97.5% |
|---|---:|---:|
| raw | -0.014572 | [-.05440,.03023] |
| optical | -0.011896 | [-.06506,.04163] |
| csf | -0.021021 | [-.08436,.04553] |
| shape_context | -0.003774 | [-.05400,.04986] |
| moments | +0.010849 | [-.05195,.07373] |
| learned | +0.009548 | [-.00298,.02763] |
| learned_stress | +0.007422 | [-.01671,.03023] |
| optical_stress | -0.006277 | [-.04736,.03404] |
| combined | -0.009013 | [-.10226,.09313] |

Null NLL 2.706639 per informative allocation stratum; these scores are not Phase156 conditional per-error NLL. No model reliably predicts the geometry-associated change above the null. Positive point estimates not evidence of superiority; intervals include zero. Fixed coefficient transfer fails; data cannot cleanly isolate geometry from word learning. Do not optimize more proxies to this dataset's error labels, or select the best point estimate and claim independent recognition.

## Targeted public-source follow-up

Necessity: unresolved primary test requires actual visual wrong identities, legal alternatives and exact geometry on unseen unfamiliar shapes without spoken labels. Phase156 and matched diagnosis cannot supply this; numeric evidence is separately absent. Search focused on raw visual choice and repeated error responses, not additional generic similarity datasets.

- Rafiei et al., Nature Human Behaviour 2024, DOI 10.1038/s41562-024-01914-8, https://pmc.ncbi.nlm.nih.gov/articles/PMC12261928/ : 60 included readers, eight digits 1–8, four speed/noise conditions, 480 images twice each, 57,600 decisions, exact noisy stimuli in principle necessary. Original data/code publicly linked https://osf.io/akwty; landing and OSF API inaccessible via available web retrieval. Related author repository https://github.com/herrickfung/indimap, tree 55991d3ec6df47e7bcb69ef1a10047f99563c9c4, tutorial/data/human.csv blob a327a5d821873d7584d7ef4403276a63662c1dab header subj,stim,mnist_index,cond,acc,rt,conf,conf_rt,sat,noise; model tutorial likewise no response identity. Tutorial data insufficient for directional confusions. Related midb_data_code README links Zenodo 23768325 but multi-GB archives include other experiments; exact useful raw member and response/stimulus linkage not verified. No bulk download or assumption missing choices from binary accuracy.
- Sablé-Meyer et al. Cognitive Psychology 2022, DOI 10.1016/j.cogpsych.2022.101527; follow-up Pajot et al. PLOS Comput Biol 2026 DOI 10.1371/journal.pcbi.1014554, https://pmc.ncbi.nlm.nih.gov/articles/PMC13440860/: six-choice delayed visual matching, 125 adults, 68 unfamiliar shapes. Important potential nonverbal source, self-paced exposure, 2s delay, near-ceiling accuracy, selected distractors not random. Follow-up repository https://github.com/MaxencePajot/geometry_in_neural_networks tree 204a4d6daa3b09df416aaa78d67d80772b2615f0 includes 2_shape_LoT/stimuli.zip, metadata and model outputs; reported analysis uses target-level mean RT rather than wrong-choice likelihood. Actual trial choices not verified. Original author's linked https://osf.io/zcb64/?view_only=7abbac57edf34b5ab98e976da1a79b6b inaccessible through current web retrieval. Not a verified primary dataset, do not request downloads or infer responses.
- Installed torch/torchvision present, no cached weights; no timm/transformers. No pretrained representation comparison executed. Published precomputed model results on other stimulus families cannot be used as predictions for G/H. Next verify weights and relevant direct response source, not claim a stronger baseline tested.

No dataset newly acquired; no user download request until exact raw files verified. Direct held-out nonverbal choice remains the essential evidence gap. Independent binary category reserve unchanged. No new synthesis or auxiliary geometry fit.

## Reproduction

Extract phase157/evidence.tar.xz and phase156/evidence.tar.xz in repository root. Run:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m phase157.matched PATH_TO_INPUTS/rtx5j-osfstorage-archive.zip phase156/out/geometry.json phase157/replay.json
```
Executed source SHA256 6291d12ed1b234c4e309cb45f8974f09c655f3f44c7ad9733064391331affe08; exact result SHA256 03ef2838b9d4bea86ce6fa7d5b0d52f6cd27c650f05bc5de7b95caf783ac92f3. Evidence archive SHA256 9f319f318210c84462e0b46651dfdc348e2ce40f5381aad9b211b024921b83d8, 9012 bytes, Git blob 461f5c55bd6f46cc4725221b49d0a7e9a00ab659. Contains exact source, aggregate results, log; no participant rows. Local Python 3.13.5, existing numpy/scipy/pandas. Initial execution succeeded; rerun adds verified disjoint word-set count and explicit untested status, same scores. All processes finished. No paid compute.
