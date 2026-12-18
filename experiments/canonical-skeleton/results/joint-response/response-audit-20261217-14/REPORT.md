# Projection attribution closes the historical diagnostic

[Run 50208510546](https://github.com/Kommynct/orthography/actions/runs/50208510546) · [Protocol](../../../PROJECTION_ATTRIBUTION.md) · [Summary](summary.json) · [All supports, constraints and bounds](records.jsonl) · [Earlier witness gallery](../response-audit-20261217-13/REPORT.md)

## The objective suppressed usable incidence in the sampled model

Consider the 34 unflagged slots. Compare the best conditional branch and cycle costs separately against the open path cost. Removing only the mean marginal charge for length changes the preferred incidence for **13 distinct slots**.

| Feature | Path wins both | Reversal to feature | Infeasible in both | Unknown |
|---|---:|---:|---:|---:|
| Branch | 13 | 13 | 8 | 0 |
| Cycle | 8 | 5 | 21 | 0 |

Branch reversals occur at B, D, G, I, L, M, N, O, P, Q, R, W and 8. Cycle reversals occur at B, D, P, R and 8. In all five the two queries return the same support with both features. Counting 18 distinct reversals would double-count five slots. Even the smallest strict winning margin exceeds .000234, against the frozen .00001 tolerance. X and 3 also reverse both comparisons but remain flagged and excluded. These are within-model comparisons at fixed sampled constraints. No comparison here assesses the resulting ink.

The original objective penalizes absolute selected length even when the fractional target has adequate total mass. Removing this term leaves only relative allocation preferences. That intervention reverses some decisions but could also overreward long supports. Do not deploy it as a fix. In particular 13 accessible branch cases and eight accessible cycle cases still favor the path. Earlier geometric constraints and actual rival comparisons remain indispensable.

## Sampled exposure is the dominant individual exclusion

| Single omitted family | Branch witnesses out of 8 | Cycle witnesses out of 21 |
|---|---:|---:|
| Total length and span | 0 | 0 |
| Short terminal | 7 | 0 |
| Per-interval exposure | 8 | 20 |
| Axis centering | 1 | 2 |
| Ink area and coverage | 0 | 0 |
| Ink centering | 2 | 0 |

All 40 omission witnesses violate the omitted family and pass the retained checks in the independent direct evaluation of the same sampled predicates. They concern 28 distinct cases. The loop at 5 remains unavailable under every individual omission. This cannot isolate a single cause for that case. An omission sufficient to recover a witness need not be necessary. The exposure rule checks three sites per interval, with exemptions based on shared graph endpoints. [B2](../response-audit-20261217-12/REPORT.md) already showed differing exposure outcomes at identical physical support. Conversely some omissions could admit genuinely redundant ink. Preserve the veto. Require physical evidence for future edits and keep exposure failures separately identifiable.

## Validation and limits

Archive 3f0c6d08 follows request b4579474 by one commit on source 4e939129. First attempt, public GitHub-hosted Ubuntu 24 x64, [Python 3.13.5 and locked dependencies](provenance.txt). [Manifest](SHA256SUMS) covers all four original payloads. [145 tests](tests.log) passed. All 390 solves completed, 216 cost comparisons and 174 omission queries. 198 incumbents, 192 solver-reported infeasibilities, zero timeouts. Largest recorded incumbent constraint or integrality residual below 1.6e−12. The direct verification shares its geometric samples with the solver. Infeasibility is numerical evidence. No claim of exhaustive continuous impossibility. Runtime 135.72 s, allocation replay 11.57 s, solver calls 119.43 s, returned-incumbent checks .066 s, peak RSS 433,796 KiB. No new rendering, extraction, transformation evaluation or glyph export.

End this investigation of the rejected 36-slot constructor. The evidence rules out optimizing solely for closeness to fractional length allocations. No new inventory, objective substitution, admission or guard relaxation. [C1](../../../CONTROLLED_OPPORTUNITIES.md) returns to independent four-identity comparisons, matching placement and arclength and separating generated-axis locks from visible improvement.
