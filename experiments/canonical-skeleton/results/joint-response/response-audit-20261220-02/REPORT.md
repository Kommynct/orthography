# Six numerical disagreements, zero changed classifications

[Run 50622061651](https://github.com/Kommynct/orthography/actions/runs/50622061651) · [Source](https://github.com/Kommynct/orthography/commit/7ae161c1b2c37e1cf968e4dd41e63d2c0f090ead) · [Request](https://github.com/Kommynct/orthography/commit/0f71f0943297a788e21d6bc2c2530aa5d8b2acc4) · [Archive](https://github.com/Kommynct/orthography/commit/c64d54a163950767730d7750c0744ae95168f8a4) · [Protocol](../../../SCORE_DISAGREEMENT.md) · [Manifest](SHA256SUMS)

**D1 remains failed.** D2 located its first failed call in the global maximum comparison. Each of the [two comparisons](comparisons.json) with 470,520 values has six errors above 1e−6. Neither comparison changed any >.74 decision. The 10,872 restart overlaps, 23,376 C3 and 24,360 early values matched exactly. These counts overlap. No threshold adjustment.

## Arithmetic

[Saved witnesses](witnesses.json) · [Every index](disagreements.npz) · [All 12 controls](../response-audit-20261220-01/GALLERY.md)

![Same-winner and boundary controls](witnesses.png)

The first and largest error is line0 row 4447. Slot 1 at phase 24 maps onto slot 0 at phase 2, raw 24 px, transform 222. The score changes from .8072976469993591 to .8072987036574615. Keeping the float32 fields and doing the dot product in float64 gives .8072986723486731. The original to mixed difference is −1.0253493e−6, including possible original field replay drift. Switching from mixed to independent fields contributes −3.13088e−8. The reference replay discrepancy is 6.66e−16 and the saved winner already maximizes the independent value. No evidence here for changing the transformation grid.

Only three distinct cases were selected. The two nearest boundary controls are fanTips1 row 27961 (.73998039 independent) and S0 row 11889 (.74000526 independent). Both retain their side of .74. This decomposition localizes the largest discrepancy. It cannot attribute every discrepancy to a particular arithmetic instruction.

## Scope and adverse cases

The [synthetic check](scope.json) confirmed the predicted logical failure. Four trials clear a single .8 while preserving every passing row. D1 credits only the original visible case. An axis-only repair cannot reduce a zero visible violation. A crossed or fresh-only repair cannot decrease a zero original violation. The clean tie supplies no improvement.

[Paired counts](impact.json) are descriptive only. Each row below reports the same flags in both tables. None of the 12 groups is clear on all 33 positions. New and repaired rows are measured against each indicated start. Both endpoints have the same six pair obligations per placement and channel.

| Change | Original nine failures, before → after | All 33, before → after | Repaired | Newly failing | Destination failures with both sides fresh |
|---|---:|---:|---:|---:|---:|
| line0 → fanTips0 | 437 → 6 | 6222 → 122 | 6222 | 122 | 52 |
| line1 → fanTips1 | 500 → 0 | 6242 → 124 | 6242 | 124 | 48 |
| S0 → T0 | 23 → 0 | 243 → 32 | 236 | 25 | 15 |
| S1 → T1 | 21 → 0 | 390 → 33 | 381 | 24 | 17 |

Both fanTips endpoints retain the specified relationships. T0 and T1 each miss three incidence probes. A lower failure count can coexist with a new conflict. Use these cases as rejection checks only. Never tune their geometry again.

## Integrity and decision

Source, request and archive are consecutive, on the experimental branch. One GitHub-hosted Ubuntu x64 CPU attempt, [locked CPython 3.13.5 runtime](provenance.txt). Preflight checked D1's pinned manifest. Ten new manifest entries match the ten archived payload paths. [177 tests](tests.log) passed in 29.111 s. [999,648 comparisons](summary.json), 14,400 transform scores, zero new renders and extractions, .534 s analysis including .350 s replay, peak 475,080 KiB. [Independent workflow check](verification.json) took .200 s. No checkpoint decisions.

[D3](../../../JOINT_REPAIR_CHECK.md) separates field and reduction precision on disjoint inputs and checks every prior score against a fresh independent calculation. Require preservation where improvement is impossible. Test one real physical intervention on fresh bounded controls only after the numerical checks and adverse replay. No grant of independent construction, scaling or reading performance.
