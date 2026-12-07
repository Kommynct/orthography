# Phase174 — frozen DINOv2 comparison on existing nonverbal data

## Method and integrity

Frozen protocol committed at 79f75aad44c8f723926649dd9dae733f5ae5c358 before computation/scoring. Same supplied checkpoint as Phase173, same Tiedemann archive as Phase158: SHA256 d955964c36804e72836598d866eca29fdf5a57dfbefffd1b263357a4a49336e4 verified. Original Phase158 audit.py recovered from prefix of pinned evidence archive (Git blob 1d6529e6d15e3b5d8fead3cf5fdb446468323824; full archive not locally transferred); complete audit.py member SHA256 9e614bed38b597a00e83c443ec6066fa4b2cf344c6a0731a6940f321824b2aac. Only unused FastReader and score_trials imports removed during execution, not decoder, geometry, original pixel fit or response semantics. Same filled silhouette approximation, not original outline retinal geometry. One unfilled image excluded, one closed, exemplar nearest matches all eight, MSE .001329–.018699, 165/320 conservative overlap with Exp6 base indices; not proof of lineage disjointness. Native baseline reproduced to all previously reported four decimals. 627 forward-pass inputs: 8 exemplars, 120 fit +180 calibration queries, 319 evaluation queries. Black on white; full-cell bicubic 224 and ImageNet normalization. All checkpoint tensors accounted; maximum unit vector norm error 1.30e-7; exemplar distance symmetry and diagonals exact. Reference-library numerical parity remains unavailable, as in Phase173.

Fit on original Exp6 nine readers/120 items; select ridge on three calibration readers/180 items. All models selected ridge 1 (also tested 12), no evaluation-based tuning. Parameters (beta sensitivity, beta lapse logit, median distance scale, calibration NLL):
- native 4.3914850872990785, -4.618969099774382, .20487191942003039, 2.0356625743819223
- CLS 5.186608801183983, -10, .6932866605874963, 1.4502936893171219
- mean 5.636311283377244, -5.284579793466488, .3900536772444051, 1.5925527805768638
- spatial 8.038047291661963, -10, .7233730048206239, 1.484230281227271
Predictions saved and hashed before reopening Exp3 choices. Original category label is experimental origin, not unambiguous objective identity. All Exp3 outcomes previously exposed, 15 readers and 4785 retained trials, 689 wrong category. No new independent validation, no reserve access. Both reserves remain intact.

## Results

Each row gives full NLL / conditional wrong NLL / higher-is-better rank / top1 / top3 / worst target rank. Frozen elastic values from original Phase158 report (not paired test, no rerun). All other metrics recomputed in this phase.

|Split (trials/wrong)|Model|Full|Wrong|Rank|Top1|Top3|Worst|
|---|---|---:|---:|---:|---:|---:|---:|
|all 4785/689|native|1.69085|2.00348|.62796|.31350|.55152|.52424|
||elastic|.9191|1.4186|.7932|.4354|.8403|.7161|
||CLS|.81473|1.26426|.84809|.48621|.90856|.77106|
||mean|.81695|1.32904|.83067|.45283|.85486|.75641|
||spatial|.91475|1.33424|.83164|.47605|.86212|.73810|
|DEV family 2385/376|native|1.62687|2.10258|.65470|.30319|.59574|.54762|
||elastic|1.0017|1.5227|.7819|.3670|.8378|.7161|
||CLS|1.07436|1.37903|.84176|.42021|.91489|.77106|
||mean|1.04740|1.44452|.81826|.34574|.87766|.75641|
||spatial|1.02460|1.37459|.83466|.45479|.86170|.73810|
|CAL family 1200/152|native|1.52795|1.93987|.56140|.28289|.50000|.52424|
||elastic|.7271|1.2476|.8388|.5263|.8882|.7879|
||CLS|.54363|.99739|.88487|.64474|.90132|.81515|
||mean|.54451|1.03679|.89145|.64474|.90789|.82121|
||spatial|.56904|1.25335|.85197|.50658|.92105|.76667|
|held family 1200/161|native|1.98091|1.83208|.62836|.36646|.49689|.58591|
||elastic|.9470|1.3370|.7764|.5093|.8012|.7337|
||CLS|.56980|1.24818|.82816|.49068|.90062|.77663|
||mean|.63138|1.33525|.80228|.52174|.75155|.75773|
||spatial|1.04212|1.31637|.80538|.49689|.80745|.77491|
|unlisted 2325/484|native|1.82615|1.94296|.67528|.36777|.60950|.54545|
||elastic|1.0973|1.3433|.8089|.4711|.8388|.7197|
||CLS|.93115|1.20279|.85537|.48347|.91736|.75897|
||mean|.97492|1.29833|.83919|.44008|.86983|.76410|
||spatial|1.03663|1.28330|.84435|.51033|.86364|.74432|
|held unlisted 495/102|native|1.92426|1.53676|.75000|.54902|.65686|.69487|
||elastic|1.0192|1.1699|.8121|.6373|.7647|.7795|
||CLS|.70372|1.21382|.81536|.41176|.90196|.75897|
||mean|.76052|1.29437|.82516|.57843|.75490|.76410|
||spatial|1.01910|1.20824|.83824|.52941|.84314|.79487|

Uniform 2.079442/1.945910/.5/.142857/.428571/.5 in all strata. Paired 4096 bootstrap seed174 against native: pooled CLS wrong-NLL reader interval [-.91994,-.57264], family [-.94206,-.58540]; rank reader [.18641,.25692], family [.16756,.28259]. Mean wrong-NLL reader [-.81436,-.54063], family [-.90290,-.49281]; spatial [-.77158,-.57535], family [-.77947,-.57321]. Held-unlisted CLS wrong-NLL reader [-.59087,-.07098], rank [-.00753,.13776]; mean wrong-NLL [-.48756,-.01409], rank [.01307,.13679]; spatial wrong-NLL [-.47707,-.18500], rank [.02520,.14712]. Only two held categories, family bootstrap descriptive rather than robust independent-family inference.

Observed correct rate .8560; predicted native .2651, elastic .5274, CLS .5715, mean .5910, spatial .5465. Severe absolute/conditional mismatch: all-stratum top directed pairs, observed count / predicted unconditional count / predicted conditioned on actual wrong trials / conditional rank.

|Pair|Observed|Native abs/cond/rank|CLS abs/cond/rank|Mean abs/cond/rank|Spatial abs/cond/rank|
|---|---:|---|---|---|---|
|jagged→protr|82|50.42/24.46/.833|68.49/27.54/.833|69.52/39.24/.833|65.12/43.25/1|
|twirl→p_curve|45|54.69/13.31/.5|69.44/38.16/1|52.92/31.09/1|44.00/21.87/1|
|pjag_m→bite|43|88.19/14.41/.5|81.33/22.24/.833|72.63/24.87/1|74.62/21.14/1|
|pjag_f→bite|35|139.65/37.24/.833|104.96/23.93/.833|110.81/31.85/.833|121.17/31.01/.833|

CLS improves broad nonverbal category choice vs elastic; does not uniformly win the stricter held-unlisted stratum (wrong NLL .0439 worse, top1 .2255 worse). Phase173 elastic wins Russian letter wrong NLL, severe pair counts remain substantially wrong for every representation. Do not promote either as validated universal observer or mix based on exposed outcomes. Preserve competing observers and freeze on new independent evidence. No further exposed-data fitting, no new synthesis.

## Reproduction and retention

Exact compare.py gzip blob a67238ea806699ceb875a6dc8dee10f9275ffd98, compressed SHA256 9e34aa20dc8822c77561ef7264c3027bc5cbfda7c1382b980c909123ea232688; uncompressed c59c3fc90cb5c268b279ecd8d0c3add23e1ad1c42d30a5cb80d738d088809872. Unpack Phase173 source.tar.gz into replay root. Extract original audit.py member from phase158/evidence.tar.xz (locate with tar -tJf) into run174/audit.py. Decompress compare.py.gz to run174/compare.py. Run:

    OPENBLAS_NUM_THREADS=1 python run174/compare.py predict /path/One_shot_drawing_task.zip out174 /path/model.safetensors
    OPENBLAS_NUM_THREADS=1 python run174/compare.py score /path/One_shot_drawing_task.zip out174

NumPy2.3.5, Torch2.10.0+cpu, SciPy1.17.0, Pillow12.3.0, safetensors0.7.0. Exact prediction hash e9354bfbabf84ad39783c13ac459a7440ce9da7fce041ff6e915fe66664d1ca9; freeze JSON a0624bf17e2a31f4baf6f44b1d74518c7d42cae4cf340b04b7a14e7952eb5b55; full results JSON b74c56140356c5da02247117dd1dd220a364d14b86db52d41cf2eea7b88895e9. Full results and predictions reproducible, not transferred to Git; rounded report and exact source/hashes retained. No raw participants, rasters or weights redistributed.

## Critical next decision: independent evidence

Test whether structural uncertainty or learned visual embeddings better predict actual six-or-more-way novel identity errors and absolute worst pairs when neither family nor reader is exposed. Current Russian reserve shares familiar identities; separate Morgenstern binary data cannot identify wrong rivals. Tiedemann categories and Sablé-Meyer families already exposed. No further proxy tuning establishes this.

Online follow-up searched Pelli 2006 26-way artificial alphabets (https://doi.org/10.1016/j.visres.2006.04.023; author papers site and dissertation catalog confirm study; no verified downloadable trial choices), Omniglot human one-shot classification (https://github.com/brendenlake/omniglot; published one-shot test images/strokes, not verified human choices), novel-shape naming (Understanding the structural determinants of object confusion in memory, 118 participants, three sets of eight learned shapes; no raw geometry/choice archive verified), BACS emerging orthographic representations (https://osf.io/85dmp/; same/different matching, not eligible), large-scale Hong et al. perceptual-space data (703 readers, pairwise 2AFC, not multiway), NOM test (https://osf.io/pv6ye/; binary), tactile shape identification (https://osf.io/us5rm/; eight alternatives but touch, not visual), Kanji Tester written-form questions (semantic/phonetic cue rather than purely visual), AttentionMNIST (author request, multilabel and filtered failures), soft digits (nonexclusive yes/no/unsure; no verified independent reader choice schema), and gridletter thesis (designer variants/aggregates, no verified raw choice logs). No qualified publicly downloadable archive established, not proof none exists. No request for speculative archives or repeat downloads.

Prospective six-choice test only if realistic recruitment, using Phase165 audited scheduler and source-independent existing unfamiliar stimuli (no alphabet generation). Need exact geometry and frozen independent source/family/reader/lineage splits, pilot separate, all offers and choices/abstention. 84 participants x48 main trials =4032 trials, 42 offers per directed pair-condition; 168 gives84 offers and ~93.1% chance >=5 errors for true 10% pair risk. These are planning calculations, not pass/power guarantees. Small pilot can diagnose only. Before any participant collection, freeze actual displays, models, negative controls, conditions and analysis. Alternatively obtain authorized raw trial responses with stimulus/choice mapping from authors (Omniglot or Pelli are specific leads; availability unknown). User input on feasible participants or author-data access is now needed. Acceptance-v1, negative fixtures and both reserves unchanged.
