# Phase173 — actual DINOv2 inference on Russian development judgments

## Frozen protocol
Protocol committed at af0d9dfc48366409a9d343bd6cacd48d1a7bc9fb before human scoring. Uploaded facebook/dinov2-small checkpoint SHA256 ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1. Configuration and processor from https://huggingface.co/facebook/dinov2-small ; functional inference implementation checked against https://github.com/huggingface/transformers/blob/v4.40.2/src/transformers/models/dinov2/modeling_dinov2.py. No transformers/timm installed; no direct numerical parity claim against official library. All 223 float32 tensors accounted for (mask token unused); 384 width, 12 layers, 6 heads, patch14, 37x37 positional grid, bicubic interpolation with .1 scale offset, eps 1e-6, GELU, LayerScale. SDPA vs explicit attention maximum absolute output differences 0.000107 and 0.000105; duplicate/batch invariance exact; unit norm errors <=1.38e-7; clean distance symmetry and diagonals exact.

66 reconstructed glyphs × clean plus nine exact frozen warp conditions +66 resize/crop sensitivity images =726 observations. Black on grey 204, 96 to224 bicubic whole cell, ImageNet normalization. Official resize256/crop224 sensitivity on clean only, no clipped ink. CLS, mean patch, flattened unit spatial patch distances; clean off-diagonal median scale; equal-weight normalized elastic+CLS or spatial. All 33 alternatives plus pooled omission. 7117 FIT/3799 EVAL, 1073 wrong, 23 omissions; five fixed morphological blocked folds. Exact frozen Phase169 baseline probability parity <1e-10. Both reserves untouched. No independent validation claim.

## Results
Blocked pooled changes relative to displacement (full NLL, wrong NLL, wrong rank; reader and family 95% interval for wrong NLL). Lower NLL and higher rank better.

|model|full|wrong|rank|reader|family|
|---|---:|---:|---:|---|---|
|CLS clean|.12433|.42800|-.04646|[.31795,.61807]|[.23209,.60251]|
|CLS displacement|.10318|.37719|-.04730|[.28098,.55871]|[.20440,.54228]|
|crop CLS clean|.12503|.42120|-.05592|[.31829,.59079]|[.19143,.62586]|
|crop mean clean|.10683|.34978|-.05801|[.27475,.44319]|[.14913,.57209]|
|crop spatial clean|.06924|.25617|-.04233|[.19292,.33859]|[.15055,.36967]|
|elastic+CLS clean|.07088|.16673|-.01184|[.09980,.23163]|[.11861,.20997]|
|elastic+CLS displacement|.02796|.11652|-.00613|[.04572,.19608]|[.01821,.18546]|
|elastic+spatial clean|.01376|.05017|-.01160|[-.01932,.09453]|[.03440,.06641]|
|elastic+spatial displacement|.00113|.03717|-.00667|[-.02445,.08395]|[-.00708,.07163]|
|mean clean|.10448|.32560|-.04926|[.25543,.40795]|[.16959,.54104]|
|mean displacement|.08018|.27620|-.05302|[.20707,.37268]|[.13666,.48479]|
|spatial clean|.06457|.23560|-.03935|[.16877,.32389]|[.16416,.36076]|
|spatial displacement|.05760|.20193|-.03484|[.11362,.30750]|[.11999,.29758]|

Wrong rank shown as signed change in *higher-is-better* normalized rank score (negative is deterioration). Group blocked rank/wrong NLL, CC CU GC GU:
- credit .7293/3.1221 .7884/2.7878 .8250/2.5818 .8880/2.1208
- displacement .7349/3.0703 .7903/2.7935 .8324/2.5334 .8871/2.0320
- CLS displacement .6868/3.3085 .7157/3.2023 .7913/2.8597 .8649/3.1985
- mean displacement .6650/3.3009 .7211/3.1725 .8043/2.7430 .8728/2.5750
- spatial displacement .6900/3.2646 .7507/3.2089 .7934/2.7136 .9203/2.0338
- elastic+spatial displacement .7252/3.1381 .7812/2.8058 .8221/2.5450 .9090/2.0212

Severe directed errors remain: GU п→ц 18/29 observed vs .807 displacement, .037 CLS warp, .236 mean warp, .196 spatial warp, .343 elastic+spatial warp; GC ь→ъ 20/29 vs 2.577,5.213,5.692,4.767,3.853; CC ь→ы 12/28 vs .375,.848,.419,.402,.413; CU з→э 13/29 vs 2.975,.268,.135,.207,2.122. Orientation NLL/accuracy micro displacement .7109/.5266, CLS displacement .7608/.5182, mean displacement .7526/.5545, spatial displacement .7848/.5070, elastic+CLS displacement .7525/.5732, elastic+spatial displacement .7337/.5266. No replacement; the mixed spatial improvement in GU does not justify changing the observer. Familiar-letter learned biases and reconstructed geometry remain confounds. Next compare the same checkpoint on the existing nonverbal Phase158 task, trained on its original separate development experiment.

## Reproduction
After Phase168/169/171 replay, extract source.tar.gz in replay root, run node run173/warp.mjs out run/observer.mjs, OPENBLAS_NUM_THREADS=1 python run173/inference.py out /path/model.safetensors courier (and georgia), OPENBLAS_NUM_THREADS=1 python run173/score173.py out ZIP. NumPy2.3.5, Torch2.10.0+cpu, Pillow12.3.0, safetensors0.7.0, Node22.16.0. Weights not redistributed. Source archive SHA256 89e34b9571b34cea6521580fb1016bc407dfad3a3a049da1cc7646949d2837d5, blob c719745f69ccd9c93f89b8885bb7167c2ca4fec6.
- geometry 7dca4b0031da40af1345b993107a507a557f64a0f13899463b1089ad2284631b; elastic 9c3c4b97b358daa1555cdb4e8b84515a203dcbb108e968001a77bdb58f54c721
- warps Courier 592851d0f266b37f9b8359c63317d2bdce3326fa0ec8d2bdc88d8b16790142f1; Georgia fe88b52a70965fe60fdf7803fdee1abff359825734bb5ab52900b7862c1eb16b
- matrices Courier 7a30e3aaf0d1f933b4453eb67f5a32b416882ddab3d27dfb07887806cc3c7922; Georgia be527b8d7889574f6962d9a31d9956dca44d4a2eb285adebd2cabf33f04c81b9
- results173.json 511693a6e8c461b08bda681f338727181793253355188772ab2e4cca2578b301; predictions 705671c2172c334d31725ab757350f19322edc0edf0c4335f2b2eba53eb62bc6.

No synthesis or change to acceptance-v1, negative fixtures or reserves.
