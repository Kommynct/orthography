# Staged human-evidence verifier — Phase 189 implementation plan

**Active direction:** combine existing evidence into one modular verifier, executed in stages. Not a replacement for [acceptance-v1](../../ci/protocols/acceptance-v1.json), [contract](../../docs/CONTRACT.md), [independent prescore](INDEPENDENT_PRESCORE_V1.json) or machine gates. Observer and solver unqualified; synthesis HOLD.

## Design

One verifier, many task-specific tests. Different datasets may constrain different mechanisms; no dataset need measure the entire reading objective. Share an observer interface and source-independent sensory representation where justified, not temperatures, noise scales, task likelihoods or learning effects by assumption. Keep stimulus/response semantics, opportunities, uncertainty, source/reader/family/lineage and exposure separate. No pooled accuracy or global score can compensate for failure.

Reuse [Phase156 protocol](../../phase156/PROTOCOL.md), its metrics/trials/partition code, original optical and frozen comparators, and archived source adapters. Keep verifier independent of candidate/generator.

## Ordered stages

| Stage | Existing evidence routes (subject to ledger restrictions) | Output |
|---|---|---|
| 0. Provenance and validity | Both ledgers, exact manifests, Phase156 and historical negative fixtures | Partition eligibility, exact/approximate geometry, response semantics, overlap, missingness, replay parity |
| 1. Sensory structure and discrimination | Phase109–119, Phase153/161/163/164, Březina oddity, Tiedemann marked parts, VCS; Omniglot geometry only | Correspondence, attachment, attenuation, position/rendering robustness, specificity, invariance, task-specific discrimination/attribution |
| 2. Direct recognition and directed rivals | Collins, Loomis, Russian exposed splits, RTNet, Sloan; Garrett retired conditional matching, prior Sablé-Meyer DEV/HOLD restrictions | Full choice likelihood, omission/wrong risk, conditional rival probabilities, asymmetry, severe/worst-pair recovery, uncertainty; digits separate |
| 3. Context and sequence | Sloan, Yeaton, VBT, Shechter, WSE, Wyllie, Loaiza, Ngiam; Marzouki deferred metadata only | Context-conditioned reports/choices, positional effects, crowding, lexical/phonological and temporal interference distinguished |
| 4. Learning and transfer mechanisms | Rastle, SFU, HOBJ, Hooper, contour learning, Karami retired conjunction test; Morgenstern/German protected | Learning and exemplar/category transfer scores; distinct schedules/readouts, no conversion of binary or short-training outcomes into learned identity or reading fluency |
| 5. Independent integration | Eligible future source/family/reader-disjoint positive and negative witnesses; no new family admitted | Existing observer gates conjunctively; prospectively frozen full probability distributions, absolute risk, severe directed pairs and uncertainty |
| Later. Solver, candidate, human fluency | Immutable protocols; no candidate | Joint empty 36-base synthesis only after authorization; final fully learned reading validation separate |

Source names are routes, not permission to reopen/refit. Omniglot human choice logs unverified; Marzouki choices untouched. Preserve German seal, Morgenstern/Russian reserves, former Sablé HOLD and all other restrictions. Binary/similarity/aggregate/approximate evidence can test its own endpoint, not manufacture multiclass choice probabilities or exact display geometry. A direct unseen-family witness still needs actual complete multiclass choices and certified original stimulus geometry in the same task. It need not cover every other stage.

## First implementation: archived-evidence runner

1. Register exact source/partition, task/stage, artifact path/hash, geometry/response eligibility, lineage/exposure, permitted operation, metric and original protocol. Derive from **both ledgers and latest exact result**, not this table. Unknown overlap or missing input BLOCKED.
2. Distinguish explicitly authorized development, archived-result replay, retired negative, protected, source-only/deferred and prospectively eligible. Replay retired results from archived metrics only; no new fitting/model selection or rereading prohibited raw outcomes. No re-split called independent.
3. Minimal common adapter/result interface around existing evaluators. Start with representative exact archived results spanning stages 1–4 and negative fixtures; verify artifact hashes/replay parity before extending. Preserve model/baseline versions, conditions, denominators, intervals, worst identity/pair and unsupported endpoints. No invented data.
4. Emit ordered machine-readable report with source/stage status (historical replay, development, blocked, not run, independent pass/fail only when eligible), first actionable blocker and all unresolved downstream gates. Run all permitted stages even after scientific failure; fail closed on invalid/unsafe inputs. Never equate execution success with scientific pass or omitted stage with pass.
5. Reuse existing regression tests. Cover source/reader/family/lineage leakage, artifact/label/order mismatches, forbidden payloads, task mismatch, actual choice-set normalization including omissions, zero support/ties/asymmetric severe pairs, uncertainty, accuracy-only and wrong-rival controls, no global-score override or automatic admission. Test routing and schema before access.

## Diagnose, then test prospectively

Separate missing provenance, nonidentifiability, implementation faults, miscalibration, severe-tail error, context/learning failure and insufficient power. Select one highest-impact falsifiable mechanism at a time from eligible development evidence, never held residuals. Freeze comparators, conditions, splits, likelihood, exclusions, uncertainty and criteria before fitting/scoring. Share latent mechanisms across task-specific adapters only under a testable hypothesis. Freeze complete predictions before eligible independent choices are opened. Preserve every failure.

Do not repeat [fusion v1](TASK_FUSION_V1.md), [v2](TASK_FUSION_V2.md), [v3](TASK_FUSION_V3.md) shared-temperature or pooled nuisance work: exposed Collins/Sablé two-cell task/family effects not identifiable, [v3 result](results/task-fusion-v3/fusion-v3-matched-20261211/REPORT.md) failed admission, tail/risk ceiling unresolved. [Phase186](../../phase186/REPORT.md) registration failed. Garrett 2/14 and Karami 5/9 auxiliary gates failed; interpreted cells retired. This verifier localizes coverage and failures, not a claim a combined observer has succeeded.

## Direct risk/rival diagnostic (Phase191)

Use the already exposed [RTNet density result](results/rtnet-density/rtnet-density-20261211-01/results.json), Git blob a2298b1469c35ddfcd61fd91bad9579ce54a96a2, ledger A96. Same two overlapping cohorts, all ten original models and four noise/policy conditions separately. No reacquisition or new fits. Verify complete 56 directed cells (all eight fixed offers), common opportunities per target, actual observations shared across models, predicted/actual aggregate and condition count parity, original metrics and failed lead.

For aggregate target row observed wrong vector o and predicted p, e=sum(o), f=sum(p), q=p/f. Decompose full aggregate KL into Bernoulli event KL(e||f) + e KL(o/e||q); not trial-level likelihood. Oracle e*q tests perfect marginal target-level risk correction holding q fixed. Exact minimax residual over r in [0,1] of max_j |o_j-r*q_j| is maximum of zero, o_j-q_j, and (o_j*q_k-o_k*q_j)/(q_j+q_k) over nonzero denominators. Derivation: intersect the scalar intervals for each rival and [0,1]; verify feasibility and attainable loss. This is a retrospective diagnostic, not a predictor, fit, threshold or admission. It cannot rule out stimulus-dependent risk reweighting that changes aggregate q. Retain source-specific interpretation and original clustered uncertainty; never tune to reported severe pairs. Conditional rival mechanism remains the priority if event correction alone leaves material residuals.

## Cross-task specificity closure (Phase194)

[Covariance diagnostic](results/rtnet-covariance/rtnet-covariance-20261213-03/REPORT.md) completed: 45/45 tests, reference parity ~1e-16; original full replay remains failed. Covariance vs shared improves mean wrong likelihood, but vs deformation both crossed confidence intervals indicate worse loss; primary max directed risk error .122842, severe recall .4; both cohorts fail. Retire mechanism. Add immutable aggregate adapters for covariance, ALICE arrangement, Greeble naming, Loaiza binding, Ngiam whole report, and SFU learning. Preserve original task units, intervals, sparse support, overlap and negative controls. No new fit/outcomes or pooling. Test whether meaningful structure beats both weak/shuffled and strong comparators; archive failures. Next certify a distinct already inventoried eligible direct-choice development partition before another fit, not another variation on exposed digit folds. If none, report the exact missing linkage/choice/geometry evidence. Keep protected reserves closed.

## Execution

[Detailed sufficiency audit](EXISTING_EVIDENCE_SUFFICIENCY.md) is reference, not startup reading. Search [live ledger](../../history/DATA.md) and exact predecessor before splits/acquisition. Broad discovery paused. Acquire only a specific missing input when a stage identifies the decision blocked and why existing evidence cannot answer it. Marzouki deferred: 5760 design rows/32 readers, 17 retained Arabic target codes round-trip CP1252→UTF8, 96 unresolved; list PDF not deployed rasters, keymap/rights unverified. Preserve responses; no repeat acquisition without concrete provenance. Haase/Fisk binary closed, Ransley deferred.

ChatGPT/GitHub only, free public CPU Actions, fresh explicit source-pinned requests, no auto retries, owner hardware, paid compute, outreach/recruitment or private acquisition. Commit registry, adapters, tests, protocol and exact results. **First milestone: executable tested archived-evidence verifier and actionable coverage/failure report.** Next: targeted development and prospective independent qualification. No new alphabet, broad search or proposal-only iteration.

[Pre-cleanup state and documentation](https://github.com/Kommynct/orthography/tree/1e7532aa26ac4daeec5107200dbfe7e0cfc104f3) retained in Git; exact evidence, source files, protocols and prior results remain at original paths. This plan does not amend frozen protocols.
