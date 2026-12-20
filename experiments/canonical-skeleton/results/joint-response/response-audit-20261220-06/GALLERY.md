# D5. Add a branch and change a curve

[Protocol](../../../BRANCH_FEASIBILITY.md) · [All row identities, offsets and transforms](index.json)

Rows show 00 unchanged, 10 with a new upward branch, 01 with a deeper arc and 11 with both changes. Compare the first and last rows and both intermediate routes. All rows remain visible, including rejections.

Slots from left to right are 0, corner or junction, 1, curved span, 2, straight span, and 3, closed oval. These are mathematical controls. Black ink shows exported regions. The separate thin curves are generating axes. Raw and minimized masks are extracted observations in 14, 18 and 24 px triplets. Offset charts run from position 0 to 32.

Blue source is transformed onto orange target. The first panel shows each group's highest visible score. Pair panels repeat this for one pair. Lost 10 and 01 panels, when present, follow a passing 0–1 comparison broken by that edit and clear in 11. Lost 11 follows the worst new failure over all pairs. Axis rows remain separate.

| Group | Failed rows | Guard pass | Support misses | Feasible |
|---|---:|---|---:|---|
| [00](00-guards.json) | 19605 | True | 3 | False |
| [10](10-guards.json) | 7006 | True | 0 | False |
| [01](01-guards.json) | 19497 | True | 5 | False |
| [11](11-guards.json) | 6460 | True | 2 | False |

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)

![witnesses](witnesses.png)

## 00

![00 filled](00-audit-filled.png)

![00 raw](00-audit-raw.png)

![00 minimized](00-audit-minimized.png)

## 10

![10 filled](10-audit-filled.png)

![10 raw](10-audit-raw.png)

![10 minimized](10-audit-minimized.png)

## 01

![01 filled](01-audit-filled.png)

![01 raw](01-audit-raw.png)

![01 minimized](01-audit-minimized.png)

## 11

![11 filled](11-audit-filled.png)

![11 raw](11-audit-raw.png)

![11 minimized](11-audit-minimized.png)

## Slots 0 and 1

![Highest visible score by group](pair-0-1.png)

## Slots 0 and 2

![Highest visible score by group](pair-0-2.png)

## Slots 0 and 3

![Highest visible score by group](pair-0-3.png)

## Slots 1 and 2

![Highest visible score by group](pair-1-2.png)

## Slots 1 and 3

![Highest visible score by group](pair-1-3.png)

## Slots 2 and 3

![Highest visible score by group](pair-2-3.png)

[Pair breakdown](breakdown.json) gives axis flags separately. Each visible matrix has sizes 14, 18 and 24 down the rows, raw then minimized across columns. Support counts only explain failures. Every score remains binding. [Transitions](control.json).
