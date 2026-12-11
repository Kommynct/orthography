# Task-aware evidence transfer v2 — locked development comparison

**Synthesis paused; fully independent human observer and joint solver NOT certified.** This is a new experiment, not a revision to v1 results. German choices remain SEALED; protected Phase160 Sablé-Meyer HOLD (75 readers) remains untouched. Do not alter original observer, independent prescore v1, acceptance-v1, previously failed Collins v3, fixtures, or glyphs.

## Hypothesis

The v1 shared parameter fit is dominated by the Collins wrong-choice counts (8,732 vs 65) and by incompatible source-distance units. Test whether *outcome-blind* geometric spread normalization makes source-specific rival-choice temperatures more transferable. Do not assume a shared error rate: Collins 9-way brief identification vs Sablé-Meyer 6-way delayed matching differ in memory and response mechanisms.

## Three distance predictors (independent of human choices)

Raw: original task-fusion-v1 distances. IQR: divide each source's entire distance matrix by the median interquartile range of distances among offered **wrong** alternatives across unique (target, offered set) configurations; never use chosen identities or response counts to determine scale. Rank: rank wrong alternatives within the actually offered set, map average tied ranks into [0,1]; has no transferable absolute-distance interpretation. All feature construction uses only original source geometry and offered-set schedule. If geometric dispersion collapses, abstain.

## Models

Within 5 reader-held-out folds compare raw separate, IQR separate, IQR pooled by all wrong trials, IQR pooled with each source contributing its own average wrong-choice NLL (diagnostic equal-family sensitivity, not chosen for promotion), IQR leave-one-source-out transfer in each direction, rank separate and rank shared, and uniform wrong-rival control. Every model fits **the same task-specific correct/incorrect risk**, strictly on training readers, using the same raw geometric nearest rival; only conditional rival choice is varied. Omissions are a separate event; do not rename them as incorrect chosen identities. No task uses 50 DEV reader splits to imply 50 independent shape families.

## Reporting

Predeclare full and conditional wrong-choice NLL, multiclass Brier, absolute reader error, source/offer-adjusted directed wrong-pair discrepancy, top-ten pair recall and opportunities, negative controls, calibrated omission event likelihood, 2,000 fixed-seed paired reader bootstraps (within each source only), and fitted betas. Never pool the two tasks into one headline number. Test source and participant lineage, immutable source hashes and deterministic run packet.

The exposed Collins geometry is hypothetical; Sablé geometry uses original image source but deployed scale/crowding differs. Source-only scale factors do not identify physical feature sensitivity; beta and scale remain confounded. A favorable result would only justify further development, not source-disjoint prospective qualification. A negative result must be retained exactly, not refitted to a favorable hypothesis. Baseline result: [task fusion v1 exposed comparison](results/task-fusion-v1/exposed-comparison.json) and [public Actions run 48874606645](https://github.com/Kommynct/orthography/actions/runs/48874606645).
