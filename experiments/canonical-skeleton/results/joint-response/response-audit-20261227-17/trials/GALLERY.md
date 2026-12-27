# Solver trials

[Input](../inputs.json) · [Worst pair](../worst-answer.json) · [All rivals](../all-answer.json) · [Rows](index.json) · [Witnesses](measurement.json) · [Transactions](control.json)

Base, worst and all in that order. Same columns as the reference, after undoing the hidden permutation. Include failures. Axis excludes signed layers. Raw and minimized triplets use 14, 18 and 24 px. Offset panels use placements 0–32. Blue maps to orange. Turnover overlays fix one row across all arms.

| Arm | Guards | Lost views | Failures | Progress | Replace |
|---|---|---:|---:|---|---|
| [base](base-guards.json) | True | 0 | 13078 | – | – |
| [worst](worst-guards.json) | True | 0 | 32 | True | False |
| [all](all-guards.json) | True | 0 | 32 | True | False |

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)

![witnesses](witnesses.png)

## base

![base filled](base-audit-filled.png)

![base raw](base-audit-raw.png)

![base minimized](base-audit-minimized.png)

## worst

![worst filled](worst-audit-filled.png)

![worst raw](worst-audit-raw.png)

![worst minimized](worst-audit-minimized.png)

## all

![all filled](all-audit-filled.png)

![all raw](all-audit-raw.png)

![all minimized](all-audit-minimized.png)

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

## repaired-all

![repaired-all](repaired-all.png)

## repaired-worst

![repaired-worst](repaired-worst.png)
