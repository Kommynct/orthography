# Next chat — develop a human-directed confusion observer, not a new alphabet

**Repo:** https://github.com/Kommynct/orthography
**Branch:** `experiment/canonical-skeleton-local-v1`.
**Mode:** ChatGPT + GitHub connector / explicitly approved free public GitHub Actions. Do not use owner's computer, paid compute, private runners, outreach, author requests or inaccessible researcher endpoints.

Start with root `AGENTS.md` and `PROJECT_STATE.md`; then this handoff, `ONLINE_EVIDENCE_AUDIT_20261211.md` and only relevant source/test files. Maintain `docs/CONTRACT.md`, `ci/protocols/acceptance-v1.json`, immutable evidence/reserves.

**Human evidence in repo:** `experiments/canonical-skeleton/evidence/development/collins_2024_confusions.csv`, transcribed directly from Collins (2024) dissertation Study One Appendix A. **11 observers; nine circle-and-radial-line stimuli ×nine allowed answers =891 cells; 15,840 target opportunities, 15,679 chosen identities (6,947 correct/8,732 wrong), 161 omissions.** 35°,45°,55° line orientations crossed with circles of radii 2.4,2.8,3.2 cm; 200-ms presentations. Figure 7 provides examples, NOT exact deployed bitmaps. Strong directional error O1S2→O2S2=476 vs reverse=202. These are real chosen identities but **exposed single-family nonalphabetic development data**, not unseen-source letter qualification.

## Implement this next

1. Build a small **Collins observer-development benchmark** using the existing CSV. Verify all 891 cells, 11 readers, nine options per stimulus, 160 opportunities per reader/target, 161 omissions, and original table accuracy. Never fill omissions with guessed identity outcomes.
2. Reconstruct the nine parametric shapes from published physical geometry for *approximate* optical diagnostic images. Verify labels visually. Preserve provenance and acknowledge missing pixel-exact deployed stimuli; do not claim reconstruction parity.
3. Compare general choice-prediction models: existing skeleton/optical similarity, a **pose-sensitive** descriptor (current rotation/reflection invariance may erase informative orientation), and simple orientation/radius/noise/response-bias baselines. Model key-choice preference, lapse, perceptual signal and individual reader variability separately where data support them. No target-specific exceptions, finite motif banks or direct memorization of the observed confusion table.
4. Report multiclass probability/log loss, wrong-identity conditioned NLL, **directed** tail recall and asymmetry, full-temptation risk vs opportunity count, worst-pair error ranking, uncertainty/reader variation, and comparison to chance/simple baselines. Reader-held-out folds are *development within one source family*, never independently qualifying source-/reader-disjoint results.
5. Add focused automated tests and a compact inspectable report. Run/test in ChatGPT + GitHub; if workflow needs changes, keep it manual, public/free, bounded and inert on routine pushes. Commit reproducible code/config/figures/results/provenance to this branch. Inspect actual figures and evidence of regressions.
6. Decide whether any **general** model improvement is supported *within this one family*. Then identify the still-required public unseen-family alphabetic target→chosen human dataset with independently validated geometry. If downloading is blocked, stop and give owner an exact direct URL rather than outreach.

**Hard stop:** no synthesis, accepted glyph updates, Phase186 gate relaxation, independent-reserve scoring, main-branch changes, glyph-superiority claims or covert paid compute. The new benchmark cannot certify fluent English reading. If the model fails, record failure and next falsifiable hypothesis rather than tuning until it looks good.

**Deliver:** tests and benchmark results (including actual negative results), approximate nine-shape chart, source and run hashes, GitHub commit, and replacement of this short active handoff rather than another historical handoff file.
