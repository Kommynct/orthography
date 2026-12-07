# Phase182 — shared observation, gain and joint choice

Status: completed development, no admission. Same exposed Loomis 46 rows/11,316 trials/4,313 wrong, exact Phase181 geometry, no new exposure or reserve. Protocol committed before scoring at 05cf244c3cc1428e4bb5235b0eac65cb1dc1b4bf. Source experiment182.py verified Git blob ef77cb25debbc2caa385b34804c4a4277a88c2fe; SHA256 31e5b0bb9bb8f7c8d961a72a2e418d962be859b3c02d539a5a845b0944cd1082. Reproduce by unpacking phase181/source181.tar.gz, recreating geometry per Phase181, placing source with experiment181.py and inference.py on PYTHONPATH, then python experiment182.py <phase181-output-dir> <verified-checkpoint>. Requires results181.json for parity. Geometry SHA256 2565b15508410f047f9a080b81b8925e0b7e6d6f911c369315cd882428dfb3cc. Full executed JSON SHA256 c01e06acbfdfeb73226f9fa090931fe37e6ae3e3d6e075c8a62426bc6fddb1ac; source plus complete rounded score table below committed; full precision reconstructible by execution.

Actual DINO inference, explicit/fast parity max .000186921; baseline NLL/rank/L1 reproduction within 1e-5. Shared Gaussian template observation preserves full Gram covariance among candidate scores; MAP/probability readout. 8192 Sobol draws, seed182, compare first4096; Gram PSD/reconstruction assertions. Median off-diagonal squared distance scale. Raw pixel gain a~N(1,g²), g=.25/.5: negative gain mass .00003167/.02275013; illustrative nuisance sensitivity, not measured human gain. Correct Gaussian marginal likelihood vs mismatched fixed-amplitude readout. Normalized pixel control. Fit noise/temperature and lapse by full likelihood on opposite alphabet, no held-family tuning. Conditional orientation NLL uses only mutually valid rows (1,651 Braille and 2,223 Latin directional wrong trials); chance ln2=.69315. Not independent readers; all outcomes developmental.

Columns: fitted parameter, lapse, full NLL, conditional wrong NLL, wrong rank, absolute wrong L1, orientation NLL, max abs 4096/8192 probability difference, 4096 minus 8192 wrong NLL, greatest absolute cell underprediction (observed/246 vs expected). Names as source.

## Latin fit → Braille score
```
dino_baseline .16 .2 1.69997 2.87856 .73967 .36095 .70803 0 0 D>E 33 vs 5.860
dino_shared_map .25 .1 1.67560 2.86214 .74220 .33746 .68935 .00736 -.00405 U>V 54 vs 24.756
dino_shared_probability .25 .06 1.74706 2.86390 .74506 .38701 .69341 .00231 -.00060 O>R 45 vs 23.387
pixel_baseline .04 .35 1.83603 3.26194 .59509 .40867 .69314 0 0 U>V 54 vs 3.312
pixel_gain0.25_marginal_map .125 .2 1.73991 2.99027 .67485 .37297 .70049 .00469 .00018 U>V 54 vs 18.372
pixel_gain0.25_marginal_probability .125 .1 1.78455 3.01073 .69874 .38422 .69291 .00204 -.00077 N>Q 48 vs 26.531
pixel_gain0.25_mismatch_map .125 .1 1.89463 3.20753 .67134 .48581 .75509 .00417 .00032 O>R 45 vs 23.216
pixel_gain0.25_mismatch_probability .0625 .2 1.85628 3.15611 .65984 .47133 .75705 .00253 -.00056 P>S 29 vs 4.905
pixel_gain0.5_marginal_map .125 .1 1.80020 3.13617 .65106 .40883 .71414 .00538 -.00003 N>Q 48 vs 13.703
pixel_gain0.5_marginal_probability .0625 .2 1.72499 2.95601 .68705 .34431 .69309 .00168 -.00005 U>V 54 vs 15.959
pixel_gain0.5_mismatch_map .0625 .2 2.19011 3.32424 .63525 .63688 .78762 .00303 -.00042 P>S 29 vs 3.862
pixel_gain0.5_mismatch_probability .0625 .2 2.19304 3.32353 .64437 .63753 .78702 .00237 -.00023 P>S 29 vs 3.885
pixel_normalized .08 .35 1.78387 2.97769 .69888 .41082 .68819 0 0 D>E 33 vs 8.989
pixel_shared_map .125 .35 1.84452 3.29530 .47920 .42918 .69331 .00413 -.00043 U>V 54 vs 3.312
pixel_shared_probability .125 .35 1.87252 3.33436 .61000 .45619 .69321 .00176 .00008 U>V 54 vs 3.315
```
## Braille fit → Latin score
```
dino_baseline .16 .1 1.83644 2.92129 .73707 .36161 .69320 0 0 M>U 61 vs 1.119
dino_shared_map .25 .1 1.77923 2.81489 .75675 .34750 .70696 .00703 .00297 M>U 61 vs 2.189
dino_shared_probability .125 .2 1.87436 2.94593 .74036 .34603 .69354 .00161 -.00231 M>U 61 vs 1.893
pixel_baseline .01 .35 1.95869 3.17212 .59007 .42526 .69315 0 0 Q>O 65 vs 3.312
pixel_gain0.25_marginal_map .125 .2 1.84577 2.94172 .70576 .41586 .69584 .00547 -.00018 M>U 61 vs 3.262
pixel_gain0.25_marginal_probability .0625 .35 1.88406 3.02655 .70333 .42851 .69327 .00120 -.00044 Q>O 65 vs 5.662
pixel_gain0.25_mismatch_map .0625 .2 2.07584 3.19699 .65363 .57665 .70455 .00352 -.00178 M>U 61 vs 2.949
pixel_gain0.25_mismatch_probability .0625 .2 2.07386 3.18682 .65744 .57611 .70277 .00281 -.00153 M>U 61 vs 3.025
pixel_gain0.5_marginal_map .0625 .2 1.88819 3.03850 .68544 .38806 .68441 .00332 .00103 Q>O 65 vs 5.856
pixel_gain0.5_marginal_probability .0625 .2 1.87494 2.98579 .69832 .39898 .69401 .00157 .00081 Q>O 65 vs 6.286
pixel_gain0.5_mismatch_map .0625 .2 2.44033 3.44148 .61354 .74865 .74134 .00293 .00201 M>U 61 vs 3.694
pixel_gain0.5_mismatch_probability .0625 .2 2.43939 3.43368 .61684 .74808 .73994 .00293 .00132 M>U 61 vs 3.937
pixel_normalized .04 .35 1.92458 3.11918 .68222 .42562 .69386 0 0 Q>O 65 vs 3.440
pixel_shared_map .0625 .35 1.94509 3.15239 .55788 .42036 .69306 .00190 -.00063 Q>O 65 vs 3.312
pixel_shared_probability .0625 .35 1.93924 3.14730 .58980 .41701 .69315 .00075 -.00051 Q>O 65 vs 3.312
```
## Decision
Shared DINO MAP improves both full/conditional NLL, rank and absolute L1 relative to deterministic spatial baseline in both directions; 4096/8192 deltas small relative to improvements. Not uniformly better in extremes: Braille U>V 54 actual vs 24.756 (baseline31.893); Latin Q>O65 actual vs19.594 (baseline27.726), M>U61 vs2.189. Orientation prediction essentially chance, worse on Latin. Gain marginalization helps pixel vs mismatched and simple pixel controls, does not resolve directed tails. No claim of causal human mechanism, no admission, no synthesis. Exact elastic replay and spatial registration remain unexecuted developmental checks; neither can establish reader-independent qualification. Keep both representations, all negative fixtures and reserves unchanged.

Public search for actual identity data: Tsai et al. 2019 Chinese optotypes PMC6399319 pooled confusion counts at last five reversals only, not absolute offers or unselected glyph family; no verified raw trial-level download. Other Braille similarity/tactile same-different and Latin letter similarity are not independent wrong-identity trials. No new qualifying archive verified. Do not request additional PDFs by default. Need actual independently collected exact-display unseen-family/reader identities and absolute pair counts; if prospective collection feasible, plan independent pilot and preregister held families/readers before scores, never repurpose reserves.
