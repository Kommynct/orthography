# Phase170 — candidate-state marginalization (completed, rejected as improvement)

Protocol frozen in 7791eb442450fc5e8bb5e826e3d8b7222641f55a. Exactly the Phase169 33-identity elastic geometry, dev split and five family blocks. Observation indices 0,1,5,9,10,14,18; candidate states 0–18; 289,674 comparisons (144,837 per font). Clean-reference parity <=5.33e-15, symmetry <=5.33e-15, diagonal <=5.90e-15. Candidate conditional energy is sum_s pi_s exp(-D(y,j_s)/T), normalized over candidates; not a normalized generative perceptual likelihood. Fit mixture, temperature and lapse on DEV-FIT only; held response columns pooled and target rows excluded in blocked fit. No reserve access. Geometry and condition-label caveats unchanged.

Blocked results (wrong identity rank / wrong NLL, group labels opaque):

| Group | Matched clean | Visibility | Displacement | All latent |
|---|---:|---:|---:|---:|
| Courier crowded | .7071 / 3.1105 | .7158 / 3.1019 | .7158 / 3.1004 | .7199 / 3.0906 |
| Courier uncrowded | .7504 / 2.8703 | .7496 / 2.8788 | .7648 / 2.9234 | .7796 / 2.8221 |
| Georgia crowded | .8388 / 2.5475 | .8191 / 2.6294 | .8244 / 2.5356 | .8296 / 2.5596 |
| Georgia uncrowded | .8853 / 2.1701 | .8923 / 1.9832 | .8844 / 2.1597 | .8935 / 2.1179 |

All-latent vs quadrature-matched clean pooled full NLL, wrong NLL, rank deltas (-.00337,-.01833,+.00866); reader 95% bootstrap intervals [-.01307,.00484],[-.03799,.00122],[-.00376,.02111]. Vs Phase169 full displacement (+.02188,+.02948,-.00899). Quadrature reduction weakens baseline; no claim of improvement. Severe residuals Georgia п→ц 18/29 observed vs .3435 expected, ь→ъ 20/29 vs 2.5577; Courier ь→ы 12/28 vs .4380. Candidate-side state uncertainty fails to resolve direction. Reject further blind noise tuning.

Replay: unpack phase171/source.tar.gz into Phase169 replay root (already completed Phase168/169 reconstruction). Run run170/launch.sh (inspect path arguments), then OPENBLAS_NUM_THREADS=1 python run170/score170.py out ZIP. Source bundle SHA256 f70c88fd1416bda9e93c6e5c99304b7390ebec1679239fbab7cb4b90eb77ff58. Results170.json SHA256 7c81a8dbe3880806ccc38f038977dcf70ebcc15ff3cb718171227dc6fe2c3622; predictions170.json SHA256 fad3bcd60a5473ec186335272c5fcd53f77dbcf7ab0d1a61ded0d1450260a850. Python numpy 2.3.5 scipy 1.17.0 pandas 2.2.3 PyMuPDF 1.26.7, Node 22.16.0. Full result regenerated locally; compact summaries only, no participant records or font bytes committed.
