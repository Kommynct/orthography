# Phase159 — retrospective calibration improves likelihood, structural tail remains

Protocol frozen 2854caa0bc90478cea270a200f60a84cf9b3bc87, implementation amendment 91d4600d34b3c6200ca5e6956a5d495261702137. No synthesis, independent reserve access, gate change, new acquisition, or paid compute. Phase158 outcomes already exposed. This is a development comparison on a single source with eight shared categories/exemplars, not independent visual identification or family generalization.

## Exact executed comparison

Original Tiedemann archive SHA256 d955964c36804e72836598d866eca29fdf5a57dfbefffd1b263357a4a49336e4. Recovered 319 valid items, 15 readers, 4785 judgments, 689 wrong. Verified entire ordered target/variant/valid array against frozen Phase158 NPZ, exact decoded binary64 arrays with XZ CRC64 and ZIP CRC32. Fortran index order handled explicitly. Reproduced frozen baseline full NLL .9191, wrong NLL 1.4186, wrong rank .7932 and pixel wrong NLL 2.0035. Original JPEG/BMP thresholded line geometry and closed filled geometry normalized identically; ordinal exact ties. No learned elastic-on-line comparison, because that would require refitting/recomputing the contour representation; line versus fill only tested as pixel ordinal features.

Five folds: train DEV four target families × 9 readers; CAL two target families × 3 other readers; HOLD two target families × 3 entirely separate readers. Report pooled out-of-reader DEV (2385 trials, 376 wrong), CAL (1200,152) and HOLD (1200,161). DEV/CAL/HOLD source same, same alternatives, all judgments already exposed in Phase158. Full loss in nats; pair MAE is mean per-row L1 count discrepancy divided by observed wrong-row count (NOT error of only the worst individual pair); conditional on actually wrong query set.

| HOLD model | Full NLL | Wrong NLL | Wrong rank | Worst target rank | Pred correct | Brier | Row-balanced pair error |
|---|---:|---:|---:|---:|---:|---:|---:|
| frozen elastic | .947028 | 1.337048 | .776398 | .733677 | .507845 | .275030 | .499742 |
| native Exp6 | 1.980915 | 1.832078 | .628364 | .585911 | .188567 | .583278 | .719851 |
| uniform | 2.079442 | 1.945910 | .500000 | .500000 | .125000 | .665000 | .807437 |
| elastic temperature/lapse | .864622 | 1.283202 | .776398 | .733677 | .576283 | .237267 | .417537 |
| elastic top-choice boost | .864622 | 1.283202 | .776398 | .733677 | .576283 | .237267 | .417537 |
| direct line ordinal | 2.861301 | 2.184126 | .473085 | .455326 | .054937 | .772840 | 1.077915 |
| direct fill ordinal | 2.067516 | 2.007912 | .631470 | .589347 | .191345 | .579336 | .762801 |
| elastic + line (conditional then full calibration) | .864622 | 1.283201 | .776398 | .733677 | .576283 | .237267 | .417537 |
| elastic + fill (conditional then full calibration) | .868533 | 1.284922 | .775362 | .733677 | .574980 | .238387 | .419463 |
| elastic + line before calibration | .944326 | 1.337352 | .776398 | .733677 | .511575 | .273467 | .489854 |
| elastic + fill before calibration | .947996 | 1.338585 | .775362 | .733677 | .510197 | .274725 | .491108 |
| CAL-selected full readout | .864622 | 1.283201 | .776398 | .733677 | .576283 | .237267 | .417537 |
| CAL-selected wrong readout | .896129 | 1.293898 | .776398 | .733677 | .548797 | .252036 | .447763 |
| known-origin hurdle (oracle diagnostic only) | .515624 | 1.337196 | .776398 | .733677 | .838219 | .101379 | .489677 |

Observed correct-origin .865833. Paired 2000 reader bootstrap temperature minus frozen: HOLD full NLL [-.089580,-.073869], wrong NLL [-.094127,-.014484], rank [0,0]; conditional on existing exposed source/items and crossfit predictions, not refitting/bootstrap over families. DEV wrong NLL worsens 1.522735→1.564871; CAL 1.247606→1.251064. On DEV reader-held targets jagged→protrusion 82 actual, 22.3241 frozen, 23.1534 temperature. DEV row-balanced pair discrepancy .652677→.687649, tail retrieval .833333→.708333. Held-family aggregate worst-rival retrieval 1.0 both before and after, only two target rows. Neither calibration nor ordinal fusion fixes the important structural tail. Oracle event model greatly reduces full NLL but relies on known true origin at inference, excluded from all selection and forbidden as a reader. This isolates event calibration as a problem but does not establish a usable mechanism.

All five outline fusion coefficients zero, fill coefficients zero in folds 0,1,2 and .00767/.01846 in folds 3,4. All boost coefficients zero. Temperature range 1.3724–1.4556, lapse 0–.00169. All multistart iterations below 450; coordinate perturbation objective improvement zero at tested step; no global optimality claim. Selection among effectively identical elastic temperature/boost/line variants driven by numerical differences; prefer simple temperature as development-only baseline, not an observer admission. Full fold fits, reader bootstrap, row matrices and results preserved. No individual trials or stimuli committed.

## Reproduction

Executed local preparation Python 3.13.5, numpy 2.3.5, scipy 1.17.0, Pillow 12.3.0. Exact prepare.py SHA256 9fd73a3579df39db2a69dab99b577866a1c214a8f5257dea34f3b5c5d8e6abc7, CRC32 2614929705. Packet SHA256 a04393580291cc0835ac42e0eac541a4fab86748edd7ce25c5c45d8d8354b514, CRC32 104925288. Packet contains participant responses and is local/private only; do not commit it. Phase158 archive blob 1d6529e6d15e3b5d8fead3cf5fdb446468323824, SHA256 3bbcb09e011d0bace01e9550f8797dca374611874b28602ad166007501a4be3b. Connector V8 exact decode.js blob 0675dd5142237033c8480b721f11b840454e9192, calibrate.js blob 30617f0d5931d9384b0e7c2ad8cf45922f5311eb. Initial C-order assertion rejected Fortran index array; fixed before any fits. Successful fit and aggregate results commit f2081efe8afd5804bc20a14638c5c5747a79f951. All original predictions unchanged.

From repo root (paths to original private source and temporary packet):
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python phase159/prepare.py /path/One_shot_drawing_task.zip /tmp/phase159-private.bin
node phase159/replay.mjs phase158/evidence.tar.xz /tmp/phase159-private.bin /tmp/phase159-replay.json
```
Node wrapper provided; actual fit executed in connector V8 using exact same source and packet, wrapper not independently executed locally. No source or family generalization claimed. Independent validation remains mandatory before resuming synthesis.

## Pretrained and independent-source blockers

Official ConvNeXt-Tiny ImageNet-1K V1 documented: https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.convnext_tiny.html , checkpoint https://download.pytorch.org/models/convnext_tiny-983f1562.pth ; official transforms bilinear 236 resize, 224 central crop, RGB ImageNet normalization. Repository BSD-3-Clause for code, TorchVision README explicitly warns pretrained weights may have separate terms; no independently verified checkpoint-specific rights/hash beyond official filename prefix, no weight redistribution. Installed torch/torchvision modules present, no cached weights; local checkpoint HEAD request DNS failed. No inference or pretrained comparison, not a negative scientific result. For next eligible baseline, prefer an explicitly licensed frozen pretrained embedding with accessible weights (e.g. DINO family with official checkpoint/license verification), matched choice sets, predeclare stages/pooling/distance and fitting before scoring; don't claim ImageNet accuracy implies human confusion validity.

Targeted repeat access to *existing* leads only: Sable-Meyer et al. DOI 10.1016/j.cogpsych.2022.101527 and Pajot follow-up https://pmc.ncbi.nlm.nih.gov/articles/PMC13440860/ verify six-choice delayed shape matching (125 readers, near-ceiling accuracy). RTNet DOI 10.1038/s41562-024-01914-8 https://pmc.ncbi.nlm.nih.gov/articles/PMC12261928/ verifies actual eight-digit response (1–8) on exact noisy MNIST test images, four conditions. Both OSF project and API links zcb64 and akwty failed web retrieval; local requests to OSF API failed DNS. Prior author repository inspection Phase157 found RTNet tutorial has accuracy only, shape follow-up target RT only; exact raw response/stimulus linkage and license remain unverified. No bulk download or user request for an unverified archive. RTNet would be a numeric control, not unfamiliar-family proof. The direct unfamiliar-family visual matching source remains critical, not a reason to acquire arbitrary auxiliary datasets.

Next: retain elastic architecture and exact frozen baselines. Need direct independent unfamiliar visual choice evidence; inspect accessible author raw archive inventories or develop a minimal preregistered counterbalanced unfamiliar-shape multiway test if targeted online-first search fails. Essential comparison: elastic versus strong fixed pretrained and structural feature-ownership representation, not another temperature tuning cycle. Preserve independent binary reserve until appropriate separate predictor/protocol frozen. No generator changes, acceptance-v1 changes or release candidate.
