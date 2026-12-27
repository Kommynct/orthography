# Solver trials

[Input](../inputs.json) · [Fixed turns](../fixed-answer.json) · [Coordinated](../coupled-answer.json) · [Rows](index.json) · [Witnesses](measurement.json) · [Transactions](control.json)

Base, fixed turns and coordinated changes in that order. Same columns as the reference, after undoing the hidden permutation. Include failures. Axis excludes signed layers. Raw and minimized triplets use 14, 18 and 24 px. Offset panels use placements 0–32. Blue maps to orange. Turnover overlays fix one row across all arms.

| Arm | Guards | Lost views | Failures | Progress | Replace |
|---|---|---:|---:|---|---|
| [base](base-guards.json) | True | 0 | 13070 | – | – |
| [fixed](fixed-guards.json) | True | 0 | 40 | True | False |
| [coupled](coupled-guards.json) | True | 0 | 0 | True | True |

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)

![witnesses](witnesses.png)

## base

![base filled](base-audit-filled.png)

![base raw](base-audit-raw.png)

![base minimized](base-audit-minimized.png)

## fixed

![fixed filled](fixed-audit-filled.png)

![fixed raw](fixed-audit-raw.png)

![fixed minimized](fixed-audit-minimized.png)

## coupled

![coupled filled](coupled-audit-filled.png)

![coupled raw](coupled-audit-raw.png)

![coupled minimized](coupled-audit-minimized.png)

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

## repaired-coupled

![repaired-coupled](repaired-coupled.png)

## repaired-fixed

![repaired-fixed](repaired-fixed.png)
