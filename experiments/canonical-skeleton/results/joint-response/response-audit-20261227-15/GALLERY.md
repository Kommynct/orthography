# D19. Signed and axis access

[Design](draw.json) · [Rows](index.json) · [Witnesses](measurement.json) · [Edges](control.json) · [Decision](summary.json)

With passes at risk and a flat local thickness response, does changing the axis and signed layer together supply a complete repair?

Columns are 0 open, 1 extend, 2 balance, 3 divide. Base is a tapered stroke with a fill and trim. Minus and plus change radii. Split shows direct subdivision. Wide adds half the taper. Boundary drops the signed layer alone. Graph keeps that layer and opens the chord. Joint does both. All arms include rejections. Axes exclude signed patches. The 14, 18 and 24 px triplets use positions 0 to 32. Blue maps to orange. Each turnover overlay holds the row fixed across all arms.

| Arm | Guards | Lost views | Failures | Progress | Replace |
|---|---|---:|---:|---|---|
| [base](base-guards.json) | True | 0 | 13070 | – | – |
| [minus](minus-guards.json) | True | 0 | 13070 | False | False |
| [plus](plus-guards.json) | True | 0 | 13070 | False | False |
| [split](split-guards.json) | True | 0 | 13070 | False | False |
| [wide](wide-guards.json) | True | 0 | 13070 | True | False |
| [boundary](boundary-guards.json) | True | 0 | 13070 | True | False |
| [graph](graph-guards.json) | False | 198 | 0 | False | False |
| [joint](joint-guards.json) | True | 0 | 0 | True | True |

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)

![witnesses](witnesses.png)

## base

![base filled](base-audit-filled.png)

![base raw](base-audit-raw.png)

![base minimized](base-audit-minimized.png)

## minus

![minus filled](minus-audit-filled.png)

![minus raw](minus-audit-raw.png)

![minus minimized](minus-audit-minimized.png)

## plus

![plus filled](plus-audit-filled.png)

![plus raw](plus-audit-raw.png)

![plus minimized](plus-audit-minimized.png)

## split

![split filled](split-audit-filled.png)

![split raw](split-audit-raw.png)

![split minimized](split-audit-minimized.png)

## wide

![wide filled](wide-audit-filled.png)

![wide raw](wide-audit-raw.png)

![wide minimized](wide-audit-minimized.png)

## boundary

![boundary filled](boundary-audit-filled.png)

![boundary raw](boundary-audit-raw.png)

![boundary minimized](boundary-audit-minimized.png)

## graph

![graph filled](graph-audit-filled.png)

![graph raw](graph-audit-raw.png)

![graph minimized](graph-audit-minimized.png)

## joint

![joint filled](joint-audit-filled.png)

![joint raw](joint-audit-raw.png)

![joint minimized](joint-audit-minimized.png)

## pair-0-1

![pair-0-1](pair-0-1.png)

## pair-0-2

![pair-0-2](pair-0-2.png)

## pair-0-3

![pair-0-3](pair-0-3.png)

## pair-1-2

![pair-1-2](pair-1-2.png)

## pair-1-3

![pair-1-3](pair-1-3.png)

## pair-2-3

![pair-2-3](pair-2-3.png)

## repaired-graph

![repaired-graph](repaired-graph.png)

## repaired-joint

![repaired-joint](repaired-joint.png)
