# E5a · Corrected work accounting and isolated LP regression

Frozen on [the E5 failure record](https://github.com/Kommynct/orthography/commit/786e0c42b3f0b89fa043707ffe4564eeecc2040c) for response-audit-20261227-28, mode `collective-four`. Apply [E5](REOPEN_SITES.md) and all its linked obligations with only the changes below. The [original run](results/joint-response/response-audit-20261227-27/REPORT.md) stopped during regression before any draw. This is a new amendment, implementation and request. No previous results supply geometry, streams, reference information or intervention targets. Both exposure ledgers checked. Retire every new draw and result.

## Decision and corrections

Keep the question of whether movement outside the original pair improves the remeasured group over the complete restriction. Keep the same fields, step, inequalities, ranking, development positions, physical probes, contingency decisions and all sixteen nominal movement choices. Preserve every actual guard, challenger evidence, the E1 starts and comparator on new streams, ceiling, tolerances, isolation, seal, independent verification, visual veto, rollback, cost ceilings and stopping rules. No stage advance without all original criteria.

* Including the two single moves requires seven new displaced edges beyond the pivot. Two changed members and two fixed ones give 4 + 8 + 1 = 13 distinct edges including the prior six. Of the twelve unrestricted challengers eight require three additional edges and four require five. Test this for all six pair choices.
* The shared-process LP returned status 4 after earlier LP calls. Run the exact three-member binding example with the same inputs, bounds and expected step .5 and peak .76 in the [isolated one-thread interpreter](collective_worker.py) used at construction. Check both to 1e−7 as before. Keep all denial and numerical checks and include the native solver message on failure. Success there would establish this environment works for that test. It cannot prove the particular source of the shared-process error. Also test the pivot transport through all indexing and cache operations on synthetic numerical arrays.

## Exact initial pruning

The early [selection](joint_competition.py) uses the unchanged first two ranking terms, worst local defect count and sum. At each of the three waves the full Cartesian product contains a choice attaining every slot's minimum count. Replacing any worse count by its slot minimum cannot increase the first term and strictly reduces the second. Score the whole product of these minimizers on every rival using all seven nominal channels. Keep prior measured choices, including the full original activation, in the evidence. Never prune a tie based on this argument. All new individual views, including local failures, are measured and archived.

This retains the dense winner including tie resolution. It also retains the greedy comparator because at each site its prior value already minimizes all earlier local counts. The new minimum can therefore be attained by staying or taking the new value. No such shortcut applies to acceptance or to either of the subsequent intervention tables. The [independent verifier](verify_collective_transaction.py) reconstructs the minimum leading tuple by enumeration, checks coverage and verifies both choices. [Regression](test_reopen_sites.py) compares with dense decisions under relabeling, exercises the worst case with no savings and a pruned case with complete displacement coverage, and tests corrupted evidence.

All 279 groups remain illustrated in fixed order. Preserve all available scores and identify incomplete early groups explicitly in [crossings](verify_reopened.py). The Boolean array `observed` distinguishes every measurement from a missing value stored as NaN. No unknown cell can count as new or repaired. For the purpose of bounding only, replace unknown nonnegative scores by zero in `nominal_lower` and `partial`. Check each omitted group is strictly worse than the anchor on its first two nominal terms. Report the number of initial combinations actually scored and the exact number of comparisons saved. Initial unconditional score extrema apply only to the measured subset. Supported extrema and the two nominal winners remain exact over the original domain.

## Work allocation

Let N ≤ 672 be the actual cost of initial nominal comparisons. Then [reserve](reopen_sites.py) 108 to displace the anchor, 112 for all nine first choices and 126 for all sixteen movement subsets. With each further displaced edge costing 18, allocate

```
available = min(29, floor((1295 − N − 346) / 18))
first = max(5, available − 18)
restricted = 7
remaining = available − first − 7
```

There are 15–29 available. The first stage uses 5–11 new edges. Three shifted edits across two sites give all six combinations in a 3 × 2 table and at most eleven new edges. After the pivot the complete four-option restriction always comes first. Then buy the remaining 3–11 new edges, up to all sixteen combinations. For both stages complete the best provisionally ranked unfinished challenger **that fits** before returning to E3's lower-bound rule after each further measurement. The restriction always permits at least one outside member to move in a fully scored challenge. With fewer than five remaining purchases the first unrestricted target must vary just one outside member. Include the exact incomplete bounds. No claim based on an unobserved crossing.

N + 346 + 18 × available ≤ 1,295 comparisons including both directions and all 1,200 settings. Still 35 renders per poll, 36 and 1,050 comparisons for H, 45 seconds per invocation, 1,672 renders total including replays and restarts, all 392,100 indexed endpoint rows, independent directional and witness checks, unchanged runtime and storage limits. One attempt on free public GitHub-hosted CPU. No replay, workflow chain, extra audit feedback, gate change or human claim.
