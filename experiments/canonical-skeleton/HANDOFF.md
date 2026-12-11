# Next handoff — Collins directed-confusion observer (2026-12-11)

Branch `experiment/canonical-skeleton-local-v1`. Read root `AGENTS.md`, `PROJECT_STATE.md`, this file, and only needed implementation/results. No synthesis, generator changes, independent reserve access, accepted-inventory edits, paid/self-hosted compute, participant contact or private archives.

## Verified development implementation

- Code `collins_observer.py`; checks `test_collins_observer.py` (**9 passed on GitHub**); explicit inert-by-default `collins-run-request.json`; `.github/workflows/collins-observer.yml` (public bounded runner, sole request commit, latest-head pin, verified SHA-256 archive).
- Successful [GitHub run 48837934989](https://github.com/Kommynct/orthography/actions/runs/48837934989); [exact archived outputs](results/collins/collins-dev-20261211-04/REPORT.md), including `report.json`, `predictions.csv`, manifest, and [schematic nine-stimulus SVG](results/collins/collins-dev-20261211-04/approximate_stimuli.svg). Archive commit `a42eeb2f8f40e1501d27b7c50cbc5d0ebb8fd174`.
- Verified original Collins Appendix A CSV SHA-256 `fccbaff571899f0c0c1685c71db0b171299034ef50bb08421b71b4183f4117ab`: 891 cells/11 readers, 15,840 opportunities, 15,679 choices, 6,947 correct, 8,732 wrong, 161 omitted.
- No original deployed pixels. Schematic circles 2.4/2.8/3.2 cm and line orientations 35/45/55°, length 5.7 cm; chosen visible **0.6-cm stroke is illustrative**, unverified, not calibrated to human labels. Figure visually inspected. Optical/reconstruction rankings subject to this nuisance.
- Leave-reader-out development (same nine-shape family). Full NLL / wrong NLL / directed top-10 recall: parameter-geometry **1.7049/1.8213/0.50** (oracle-like physical parameter baseline, not generic); pose-sensitive optical **1.7207/1.8617/0.90**; canonical pose **1.7469/1.8933/0.20**; identity+bias **1.8297/2.0262/0.20**; original canonical invariant **2.0267/2.3372/0.00**; uniform **2.1972/2.0794/0.10**. Main directed tail O1S2→O2S2 observed 476, inverse 202; optical predicted 434.61/264, invariant 77.43/77.42.
- Response-prior, lapse, precision grid selected **only using ten training readers** in each fold; omissions left unassigned. Reader-level risk, full probabilities, bootstrap intervals, worst pairs and asymmetry archived. Reconstructed images are nonqualifying. Existing `engine.similarity` remains unchanged; evidence supports **testing** anchored optical comparison, not replacing research acceptance scorer.
- Failed setup diagnostics kept in Actions runs 48837469252 (preflight NumPy import), 48837569460 (thin glyph vanished at 14px), 48837755203 (fixed center-shape visibility cutoff). Fixed workflow guard; used explicit schematic stroke thickness without modifying project config. No hidden model admission.

## Next decisive work

1. Audit **renderer nuisance sensitivity** on the same exposed family: plausible stroke widths, line anchoring, polarity, contrast and viewing-scale uncertainty. Record prediction ranges, avoid tuning/selecting approximations by Collins outcomes; make failure explicit.
2. Freeze a transferable, orientation-aware observer and evaluation protocol **before** any truly independent human-choice glyph-family source. Existing Latin/Braille and Collins splits are exposed and cannot qualify. Keep `history/DATA.md` and Phase186 reserves sealed.
3. Only obtain a second source if a **verified direct public data URL** provides actual target→chosen multiclass responses, exact stimulus geometry and usable participant/source splits. If its download fails, stop and give owner the direct URL. No author outreach. Never restart synthesis or claim alphabet superiority without independent qualification.

The active source ledger is `ONLINE_EVIDENCE_AUDIT_20261211.md`, frozen gates at `ci/protocols/acceptance-v1.json` and `docs/CONTRACT.md`. Replace this handoff as work progresses; do not append historical prompts.
