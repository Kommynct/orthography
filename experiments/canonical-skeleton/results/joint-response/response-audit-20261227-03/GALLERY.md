# D7. Bifurcate the end of a bridge

[Protocol](../../../FORK_REPAIR.md) · [Coordinates and rows](index.json) · [Peak witnesses](measurement.json) · [Decision](summary.json)

Both groups, including any rejection, appear in start and end order. Columns 0 to 3 show the changing fork, the centered junction, the segment and the cycle. The forward edit adds two limbs to the right tip of slot 0. All other spans stay in place.

Ink and generating axes are separate. Raw and minimized triplets use 14, 18 and 24 px. The full placement panels follow offsets 0 to 32. Blue is transformed onto orange. The first overlays show the highest visible match per group. Pair panels repeat that comparison for each pair. Turnover panels hold one indexed comparison fixed.

| State | Guards | Lost views | Score failures | Feasible |
|---|---|---:|---:|---|
| [start](start-guards.json) | True | 0 | 6699 | False |
| [end](end-guards.json) | True | 0 | 1694 | False |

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
