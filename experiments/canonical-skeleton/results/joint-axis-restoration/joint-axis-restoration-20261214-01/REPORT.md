# Phase213 — failed collective-axis construction

[Exact frozen summary](summary.json) · [tests](tests.log) · [filled](controls.png) · [generated axes](generated-axes.png) · [minimized](minimized-controls.png).

Source 159d76af5b3b4b3279e75caa14066d54110cc238; archive head 267d76cc114bd9859f6b5d3c2ec475f4aa056d08. Four connected controls; no initial geometry guard failures. Every identity originated as a two-edge deformation of the same neutral axis.

- 41/42 axis/skeleton comparisons exceeded .74; all 36 actual raw/minimized rows failed. Worst .9918044805526733; total excess 6.451394591331482.
- No exact affine-copy flags; minimum full-region residual .1730736925994351. This does not imply structural distinction.
- Zero of nine transactions accepted. All three smooth proposals failed parameter bounds (maximum initial handle 8.362767271887442 versus +/-7). Identical topology proposals were repeated on an unchanged state. Extension failed radial center and curve regularity; bridge introduced a new skeleton violation.
- Valuable geometry restrictions retained. Common topology and unavailable smooth steps invalidate any inference that a functioning continuous LP or topology-adaptive constructor cannot restore distinction.

Archive remains negative evidence, never a seed. Phase214 investigates joint allocation of free structural supports from empty geometry. No threshold changes or recognition refinement.
