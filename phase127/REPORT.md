# Phase127: actual Sloan geometric observer, prospective rejection

## Source and execution

User supplied sloan-stimuli.zip, all 11 PNGs match the pinned Git blobs in phase126/ASSETS.md. SHA256 b6d3487af10cff7a239460399f1def960a200e9180e007da7a2956f6dd9406b6. Nine response glyphs DHKNORSVZ, X and b also contribute to the original image crop. All 1024x1024; grayscale except opaque grayscale RGBA b. Source ImageBounds crop is the full canvas. Historical CriticalSpacing code and paper support random distinct flanker letters and this disk mode; historical renderer/binary and realized flankers are not certified. Verified original 196 crowding MAT files again. Width range .13278604716230824–5.48044231015345 degrees; spacing/width fixed. No further source upload needed for either archive.

Protocol committed 151098146a833f2d53e7162520e7f7f950ce8393; exact frozen calibration digest and selection committed 8c775c9c68e8ebabc3d3abc833e43b4910c36d29 before evaluation. Source geometry.py committed af41e3c49e1ad788e805599e2b8a396fb1c47066 and exact git blob b4f6d5976449b875c0e7f9e0e0bce52d1912d926 matches executed file. 64 successful fits, derivative directional checks <1e-5. Initial streaming execution failed before execution; one bounded batch timeout occurred after its fit files had been written; separate freeze/evaluation completed. No GitHub Actions or paid usage.

Prospective comparison: first 19 Phase126 development readers fit (2660 at 5deg session1); next 10 development readers select (1400 at 5deg session1); original 10 calibration readers' unused session2 at 5/10deg evaluate (1400 each). Readers disjoint within this phase, not an entirely new population; previous session1 outcomes informed Phase126. Original Phase126 held readers not reused. Reserve data were loaded during preparation, not scored until freeze. Same-target and three held-target folds score the same 2800 unique evaluation trials. Each held-target fold withholds three target identities from fit and calibration but keeps nine response alternatives. No held-target identity is genuinely a new alphabet or unlearned symbol.

Full normalized choice baseline uses response bias, correct offset, log normalized spacing and meridian. Native, physical (foveal CSF applied at actual target width, not peripheral-corrected), 64-point shape-context contour matching, combined, latent aligned-image pooling over 28 equally probable distinct unknown flanker pairs, uniform lapse, random-flanker substitution. All geometry influences correct as well as wrong-choice probability. No target-specific learned identity term for geometric models. Empirical same-target reference uses learned identity/conditional rival counts. Regularization selected from 2,12 on calibration. Structural selected in all four folds. Latent flankers are marginalized hypotheses, not known trial stimuli.

## Outcome

See evaluation_summary.csv (rounded to 9 decimals; positive reader/target gains against baseline). Selected structural full / correct / conditional wrong NLL:

| Split | Baseline | Structural | Positive readers |
|---|---|---|---|
| Same 5deg | 1.144734 / .559669 / 2.027451 | 1.133720 / .561816 / 1.981847 | 9/10 |
| Held target 5deg | 1.164525 / .572159 / 2.052754 | 1.159325 / .582807 / 1.997835 | 5/10 |
| Same 10deg | 1.254516 / .603189 / 2.039951 | 1.250105 / .607254 / 2.013403 | 6/10 |
| Held target 10deg | 1.275734 / .620173 / 2.053214 | 1.287736 / .640654 / 2.026655 | 4/10 |

Correct-event NLL worsens in all four splits; correct Brier also worsens throughout. Held 10deg structural overpredicts correctness .772284 vs .680714; baseline .765056. Same-target empirical model stronger at both eccentricities (1.116208 and 1.234570). Physical comparator fails transfer badly at 10deg (same 1.487653, held-target 1.507207; overpredicts correct ~.886). Latent pooled native not selected over direct native; lapse and swap have nearly indistinguishable NLL and do not establish mechanisms without actual flanker identities. Retrospectively better held results are not new selections. No new admission, no synthesis or solver gate change. Marginal error counts cannot separate feature loss, feature assignment and incorrect object recognition.

## Exact evidence

Executed source SHA256 f4a0c79bf2e523286b6b6b198dfcd4cc7d161fedc7108ac79bb91b25ab7186b9; calibration.json 9dc42ccbf6f68cefe1d3d710e634ffc2c467e2ef472e33e655081d019bcfa94b; evaluation.json 2efbba0243b772f728b0e464791d84485918b0f481f6fe8267a4f28a01792995. Exact aggregate result bytes and source preserved in conversation artifact phase127-evidence.zip (SHA256 45970670b43c4de91d514f83dc2ccd06af7b97b1705142a84ff66f2582f804d1); not yet transferred into Git. No individual response data in that archive. Repository has exact source, protocol, frozen calibration summary and held aggregate table; independent replay pending.

Replay from root: run geometry.py with prepare, then fit for fold -1,0,1,2 and model baseline,native,physical,structural,combined,pool,lapse,swap, then freeze and eval (same positional arguments: crowding-data.zip sloan-stimuli.zip RESULTS; fit adds fold and model). OPENBLAS_NUM_THREADS=1. Do not use exposure of this evaluation for future blind claims.

## Next action

Avoid further sole-distance refinements. Need source with actual stimulus feature responses or known flankers and explicit response semantics. See ACQUISITION.md. Auxiliary continuous/appearance datasets test mechanisms, not learned-script recognition or alphabet validity. Prioritize feature survival and positional assignment, with a prospective split before analysis. Continue Phase119 constrained architecture; independent acceptance-v1 unchanged. No production generation against this rejected readout.
