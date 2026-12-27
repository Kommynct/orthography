# D12. Add one stem without changing the closed path

[Protocol](../../../PROJECTING_STEM.md) · [Rows](index.json) · [Winners](measurement.json) · [Decision](summary.json)

Start above end, including rejection. Slot 0 gains a rightward stroke. The centered fork, twin counters and symmetric loop are fixed. Filled ink and generating axes are separate. Raw and minimized triplets are 14, 18 and 24 px. Offsets 0 through 32. Blue maps onto orange. Pair overlays maximize the visible match. Turnover views fix the row.

| State | Guards | Lost views | Score failures | Feasible |
|---|---|---:|---:|---|
| [start](start-guards.json) | False | 66 | 8710 | False |
| [end](end-guards.json) | False | 66 | 4353 | False |

[Transition and rollback](control.json)

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)

![witnesses](witnesses.png)

## start

![start filled](start-audit-filled.png)

![start raw](start-audit-raw.png)

![start minimized](start-audit-minimized.png)

## end

![end filled](end-audit-filled.png)

![end raw](end-audit-raw.png)

![end minimized](end-audit-minimized.png)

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

## repaired

![repaired](repaired.png)

## lost

![lost](lost.png)
