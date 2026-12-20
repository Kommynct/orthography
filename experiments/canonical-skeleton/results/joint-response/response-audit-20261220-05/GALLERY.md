# D4. Two changes in one four-slot state

[Protocol](../../../JOINT_FEASIBILITY.md) · [Positions, comparisons and transforms](index.json)

Rows include every rejection. 00 is unchanged. 10 deepens slot 0. 01 shallows slot 1. 11 changes both. Compare 00 to 11 directly, or through either middle row.

Columns from left to right are 0, open path with straight ends, 1, single curved span, 2, three rays, and 3, closed loop. These are mathematical controls. Filled panels use the exported ink. Axes are the generating curves. Raw and minimized panels use the extracted masks in 14, 18, 24 px triplets. Offset rows are numbered 0 to 32.

Witness overlays transform blue onto orange. The first set selects each group's highest visible score. Each pair panel below fixes one pair of slots across all four groups.

| Group | Failed rows | Guard pass | Support misses | Feasible |
|---|---:|---|---:|---|
| [00](00-guards.json) | 5854 | True | 8 | False |
| [10](10-guards.json) | 6535 | True | 49 | False |
| [01](01-guards.json) | 7073 | True | 0 | False |
| [11](11-guards.json) | 680 | True | 41 | False |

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

## Passing comparison lost at 10

![Same row across all groups](lost-10.png)

## Passing comparison lost at 01

![Same row across all groups](lost-01.png)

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
