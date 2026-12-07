# Phase186 pre-score freeze

Only exposed Loomis rows are to be scored. No Phase186 response scoring yet. Exact source Git blob 8d5c04a94a8ccc96513344f13267554c7f0c1052. SHA256:

- experiment186.py f3e12953dd9e9ba3c6128904670b0a44d958d7b8e9cf5ba0ed22765f26a126e0
- braille_dino_gram.npz 1212e09dcb3675cb531d603b7e759ac30199a68c973dfd630dc736a8c477c2fe
- braille_pixel_gram.npz 272f4ce5291e21d4f78bc288f86fedc42e10b33504c73d93be89008fde3a8fe2
- latin_dino_gram.npz 11c5a4fd9dd9fe4b618342987f40e735d590a804705c32757a850737ffcde3df
- latin_pixel_gram.npz a4aa01e9dc6bd432cba23bed9802044c84f38aac04916ccc5016104ba2e8afa1
- braille_dino_pred.npz 7bc263012c7fe40ddf364e000d81a207ba998f0b4f208fdd8b45acd0e9c04028
- braille_pixel_pred.npz b77020b4db0127755ba13500ed0931e14dad61e875a2da76f110244954dff2c9
- latin_dino_pred.npz c468862d72fb9325d418b0cf387992090da0008c494f2c6077421b95e8fd18ac
- latin_pixel_pred.npz 727b2e26ca1baadd7773f6c9eec026a6a663bbd11ac2c57f5cc2f467c2f25300

Mass change max Latin .0012080181660881761, Braille .0009729387553604196; tiny edge mass loss, not exact no-clipping. DINO explicit/reference normalized fast L2 Latin 2.3194052118924446e-06, Braille 2.265613829877111e-06, duplicate exact. All 260 images, norm, Gram PSD, reconstruction and normalized prediction checks passed. Compute chunk retries completed without parameter changes. Protocol unchanged.