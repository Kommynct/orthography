# D4. Coverage and a real pass conflict still leave no feasible group

[Protocol](../../../JOINT_FEASIBILITY.md) · [Source](https://github.com/Kommynct/orthography/commit/6eeb1c1af056726031ea487e27e1fe44853297c2) · [Request](https://github.com/Kommynct/orthography/commit/24d4a004fd7cd953fa980fe8b773dc72a85ca66a) · [Run 50633874861](https://github.com/Kommynct/orthography/actions/runs/50633874861) · [Archive](https://github.com/Kommynct/orthography/commit/8f664f5c75935ae6cd82deabd6983adfd292fb77) · [All groups and offsets](GALLERY.md) · [Control](control.json) · [Verification](verification.json) · [Hashes](SHA256SUMS)

**Bounded negative.** Each edit alone broke the same 1,037 passing rows on the edited pair. Both edits together kept those rows clear. Yet **498 other rows of that pair failed in all four states**. Even perfect support could not make any of the four groups feasible under this observer. No coupled solution, protected step, replacement or proposer evidence. Retire the control.

![Exported ink. Rows 00, 10, 01, 11. Columns extended bend, single cubic, junction, loop.](controls.png)

## What failed

Each group has 39,210 rows. The editable slots 0 and 1 cover all initially failing pairs. All groups passed physical, legacy, export, topology, continuous region and supported exact checks. The fixed pair 2–3 always passed. The two other pairs involving the loop always passed too.

| Group | 0–1 failed | 0–2 failed | 1–2 failed | Total | Peak | Axis failures | Support flags |
|---|---:|---:|---:|---:|---:|---:|---:|
| [00](00-guards.json) | 5,498 | 356 | 0 | 5,854 | .919312 | 1 | 8 |
| [10](10-guards.json) | 6,535 | 0 | 0 | 6,535 | .996241 | 1 | 49 |
| [01](01-guards.json) | 6,535 | 356 | 182 | 7,073 | .999769 | 1 | 0 |
| [11](11-guards.json) | 498 | 0 | 182 | 680 | .839009 | 0 | 41 |

The 6,535 shared rows partition exactly into the 1,037 pass conflicts, 5,000 that fail until 11, and 498 persistent failures. The largest absolute score interaction is .767665 on both calculations. [Row 5319](lost-10.png) goes .683102, .959695, .998945, .507872 at 24 px raw. [Row 2402](lost-01.png) exhibits the same pattern at 18 px raw. This is a real interaction under pass protection, insufficient to establish necessity when no solution exists.

| Edge | Passing at risk | Repairs | New failures | Peak excess decrease | Protection |
|---|---:|---:|---:|---:|---|
| 00 → 10 | 13,751 | 356 | 1,037 | −.076929 | Turnover, peaks increase, support loss |
| 00 → 01 | 14,107 | 0 | 1,219 | −.080457 | Turnover, peaks increase |
| 10 → 11 | 13,070 | 6,037 | 182 | .157232 | Turnover, support loss |
| 01 → 11 | 12,714 | 6,393 | 0 | .160760 | Scores protected, destination support fails |
| 00 → 11 | 26,821 | 5,356 | 182 | .080304 | Turnover, support loss |

Both orders reproduce the direct export. Each of the five isolated transactions restored the exact original bytes. Neither intermediate earned protected progress. The absence of a fully feasible intermediate alone would not have ruled out either route.

## Earliest loss and separate score obstructions

[Trace logic at the frozen source](https://github.com/Kommynct/orthography/blob/6eeb1c1af056726031ea487e27e1fe44853297c2/experiments/canonical-skeleton/feasibility_observations.py) requires the entire six-stage chain in both support cells. A minimized apex miss therefore also flags the raw cell. **41 flags in 11 represent 23 distinct offset and size observations**, all at slot 0. Eighteen lose the one-unit apex probe during minimization and five lose incidence. Slot 1 in 00 has two minimized apex losses and four minimized incidence losses, giving eight flags over six views. The two losses coexist in 10. In 01 all views retain support.

All affected raw paths have two terminals and no junction. [Pruning](../../../skeleton_geometry.py) only removes terminal-to-junction twigs. The first change is therefore in the fitting and redraw portion of minimization. The evidence does not separate the fitted primitive from its rasterization. Slot 0 at offset 10 and slot 1 at offset 25 lack a two-terminal depth at 14 px minimized. Each edit moves the other 197 observed depths in the intended direction. Both miss the 198-view requirement.

A post-run join of [row identities](index.json), [turnover](control.json) and [11 support](11-guards.json) separates two problems. Subtract the 10 → 11 repairs from the complete 0–1 block. All 498 survivors are minimized comparisons, 489 at 14 px, six at 18 and three at 24. Of those, 193 involve an apex miss and 98 involve an incidence miss. **207 fail with both operands supported**, including [the peak](pair-0-1.png) at phases 31 and 19, transform 960. The [182 newly failed 1–2 rows](pair-1-2.png) all have support. They include **79 raw at 18 px** and 21, 55 and 27 minimized at 14, 18 and 24 px. Even a perfect correction confined to minimized masks would leave a raw obstruction. No score or guard changed in this attribution.

![Blue transformed source over orange target at the maximum visible similarity in each group](witnesses.png)

[Axes](generated-axes.png) · [Raw triplets](raw-controls.png) · [Minimized triplets](minimized-controls.png) · [All offsets, witnesses and rejected groups](GALLERY.md)

## Verification and decision

[199 tests](tests.log) in 33.723 s. [Public hosted runtime](provenance.txt), Ubuntu 24.04 x64 image 20261129.29.1, CPython 3.13.5. [Experiment wall](elapsed-seconds.txt) 233 s excluding tests. [Primary](measurement.json) 114.716 s, 541,468 KiB peak, including 61.420 s rendering and extraction, 23.930 s guards and 28.985 s scoring. [Restart](restart.json) 110.356 s, 558,292 KiB peak, including 60.783 s rendering and extraction, 24.304 s guard and integrity checks, 25.269 s independent scoring. Across both passes 1,056 placement renders and 3,168 masks of each kind. Each scorer reused 2,083 of 3,184 point requests and evaluated 240,044,400 directed transformations. All 156,840 maxima and selected scores agree within 1.12e−15 and 1.00e−15 respectively. [Decision](summary.json) .817 s, 403,216 KiB. Final independent check .139 s, 413,388 KiB.

Keep the original verdict. Separate stage-local explanations from the joint support veto in future audits. Test whether a physical change of incidence can separate a fresh group where two changes of depth left conflicts. No observer adjustment, inference about general capacity, recognition or reading, or future reuse as design geometry.
