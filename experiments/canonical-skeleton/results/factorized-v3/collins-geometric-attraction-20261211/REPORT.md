# Geometric response-attraction v3 — exposed development, FAILED predeclared advancement

Protocol: [EXPOSED_GEOMETRIC_V3_PROTOCOL.md](../../../EXPOSED_GEOMETRIC_V3_PROTOCOL.md). The hypothesis and all advancement checks were committed in `246cf8645f12f59367faa7d4f2f661fc5974de0b` before the model's evaluation run. The Collins source **was already exposed** and informed model selection; this is NOT independent validation or observer admission.

Reproducible [GitHub Actions run 48848074423](https://github.com/Kommynct/orthography/actions/runs/48848074423): **20 tests passed** with existing hashed CPU Python dependencies; all 11 leave-one-reader-out fits and exact result JSON archived.

## Mechanism

A visual symbol with high geometric affinity to the other offered symbols may act as a response attractor, above and beyond its pairwise distance to the target. V3 standardizes the log of mean exp(-optical distance) across all offered options, then learns just **one global weight** on the other ten Collins readers. No handpicked confusions, symbols or per-identity response rates; frozen v1 and v2 code untouched. This hypothesis relates to [Luce biased choice, and perceivability/similarity/bias distinctions](https://pmc.ncbi.nlm.nih.gov/articles/PMC3271710/), but those findings do not prove optical affinity predicts bias across glyph families.

## Collins 2024 human responses: 11 readers, one exposed radial-symbol family

| Metric | Original v1 | V2 factorized | V3 attraction |
|---|---:|---:|---:|
| Full-choice NLL (lower) | 1.7207 | 1.6959 | 1.6864 |
| Wrong-choice conditional NLL (lower) | 1.8617 | 1.8049 | 1.7879 |
| Brier score (lower) | 0.7407 | 0.7461 | 0.7441 |
| Absolute wrong MAE, reader×target (lower) | 0.1441 | 0.1505 | 0.1505 |
| Directed top-ten recall (higher) | 0.9000 | 0.9000 | 0.7000 |
| Top-ten observed-count coverage (higher) | 0.9847 | 0.9631 | 0.8743 |
| Asymmetry sign agreement (higher) | 0.8000 | 0.7143 | 0.6571 |

V3 minus V2 paired bootstrap across whole held-out readers: full-choice NLL 95% CI **[-0.0162, -0.0017]**; conditional-wrong NLL 95% CI **[-0.0312, -0.0031]**. The uncertainty pertains to readers **within this one exposed family**, not to unseen-family generalization. Fitted global attraction weight range **0.1786–0.2149**, all positive; no manual tuning or pair exceptions.

Largest actual directional confusion: O1S2→O2S2 **476/1760**, reverse **202/1760**. Predicted forward/reverse: v2 **284.9200/264.1500**, v3 **355.5700/304.7300**. V3 improves forward count but worsens top-ten coverage and global asymmetry signs.

## Predeclared decision

**FAIL**: although both likelihood intervals favor v3, the full predeclared advancement criterion explicitly prohibited degrading top-ten count coverage, asymmetric sign agreement, and absolute error outcomes. V3 lowers top-ten count coverage from **0.9631 to 0.8743**, and asymmetry agreement from **0.7143 to 0.6571**. Absolute wrong MAE remains unchanged, not improved.

**Do not promote v3, retune exposed data to force a pass, or resume synthesis.** Its code and negative outcome remain as inspectable research; any future version needs an independent source-disjoint visual wrong-choice dataset and freeze-before-outcomes protocol.
