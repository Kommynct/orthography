# Phase171 — directional potential diagnostic (completed)

Protocol frozen at 1761197a3df9c3c8fd0ae3c0435025bccdf6d63c. Conditional on unordered-pair wrong event, fit exposure-offset logistic log odds log(Pij/Pji)=u_j−u_i with ridge 1, on 7117 DEV-FIT trials, evaluate 3799 DEV-EVAL trials (1073 wrong identity, 23 omissions). This is a diagnostic of cycle-consistent direction, not a multiclass predictor or unseen-family observer. Same identities exposed, no reserve access. Pair-smoothed comparator and cross-font transfers; group labels opaque. All fits converge, gradient infinity norm <1e-4.

Orientation NLL / directional accuracy:

| Model | CC | CU | GC | GU |
|---|---:|---:|---:|---:|
| Exposure-only | .69419/.53119 | .69659/.53041 | .69156/.53276 | .70166/.32075 |
| Same-group potential | .48118/.76560 | .44840/.80405 | .43844/.81379 | .38904/.80189 |
| Same-group pair-specific | .47281/.76749 | .50044/.68581 | .47151/.78966 | .36765/.78774 |
| Other-font same opaque label potential | .74590/.62004 | .43138/.83784 | .65354/.62759 | .41716/.78302 |
| Other-font opposite opaque label | .81038/.55198 | .64942/.68243 | .60798/.66207 | .57367/.74528 |
| Other-font pooled potential | .76019/.62193 | .55695/.72297 | .59954/.70690 | .47812/.79245 |
| Other-font same opaque label pair | .73041/.54537 | .48056/.70608 | .62701/.69828 | .38999/.73113 |
| Other-font pooled pair | .75864/.53308 | .58217/.67230 | .58425/.74828 | .42628/.81132 |
| Same potential + other residual | .59923/.72968 | .63910/.67568 | .48082/.76897 | .39169/.81132 |
| Phase169 credit | .70605/.43667 | .70504/.53378 | .70881/.39310 | .70926/.28302 |
| Phase169 displacement | .68478/.54064 | .77055/.41892 | .70263/.56552 | .78029/.50000 |
| Phase170 matched clean | .78571/.42155 | .95027/.41216 | .70812/.49310 | .76298/.23585 |
| Phase170 latent visibility | .74922/.48015 | .95868/.37162 | .75893/.48966 | .74917/.52830 |
| Phase170 latent displacement | .76159/.42344 | .90436/.39865 | .70095/.52069 | .79044/.27358 |
| Phase170 latent all | .73399/.46503 | .77976/.45946 | .70473/.42069 | .68709/.46226 |

Reader bootstrap exposure offsets per reader, delta orientation NLL vs same-group potential: chance +.23908 [+.20047,+.28745]; pair-specific +.00986 [-.00947,+.03519]; same potential plus other-font pair residual +.09653 [+.05282,+.13072]; credit +.25143 [+.21128,+.29921]; displacement +.25596 [+.20746,+.31899]; latent all +.27268 [+.23727,+.31568]. Thus identity-wide potential captures a large part of direction, but identity labels cannot transfer to novel glyphs. Learned familiarity, perceptual visibility, response policy, row normalization and source condition remain confounded; cannot infer causal response bias. No evidence that more local noise tuning will fix this. Test geometry-predicted candidate propensity in Phase172.

Replay after Phase170: OPENBLAS_NUM_THREADS=1 python run171/direction.py out ZIP. Bundle phase171/source.tar.gz SHA256 f70c88fd1416bda9e93c6e5c99304b7390ebec1679239fbab7cb4b90eb77ff58; results171.json SHA256 75e3c3a7f32c0cefb3be96f5401470fc037c3113a5c679c9ac80ae4bbcd02d09. Compact results only; full result regenerated with archived source. All reserves and immutable acceptance unchanged.

Pretrained comparator: DINOv2 small checkpoint documented at https://huggingface.co/facebook/dinov2-small/blob/main/model.safetensors (SHA256 ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1); attempted download failed, local DNS unavailable, no cache. No fresh inference or claim. New data search: Pelli et al. 2006 doi:10.1016/j.visres.2006.04.023 includes 26-way trained/artificial alphabets, but no public raw chosen-identity archive verified. No speculative dataset request. 
