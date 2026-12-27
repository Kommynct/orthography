# E4 · The limiting pair changed after growth

[Protocol](https://github.com/Kommynct/orthography/blob/ead32cf9bc375cc24cdcce23776bd3e3e31006b7/experiments/canonical-skeleton/NETWORK_GROWTH.md) · [Source](https://github.com/Kommynct/orthography/commit/ead32cf9bc375cc24cdcce23776bd3e3e31006b7) · [Request](https://github.com/Kommynct/orthography/commit/2ed31b18e08b86c125b738bb9f79d286985f9a68) · [Run 52074948985](https://github.com/Kommynct/orthography/actions/runs/52074948985) · [Archive](https://github.com/Kommynct/orthography/commit/06cf5950edc4c7bcccbac682f34bcfaecf3fdb9b) · [Manifest](SHA256SUMS) · [Tests](tests.log) · [Runtime and inputs](provenance.txt)

**Stage 4 stays open.** Free branches survived both construction positions on all six distinct probes. All six joined probes lost support. The growth subset improved the best nominal peak with support on each start, yet only one mixed choice cleared two positions on B. Every submitted group failed. On B and C the *entire* ordinary failure set involved a previously clear member that could no longer move. On C this happened with full feature survival. Reopen the choice of sites after observing a change.

[Empty](empty.json) · [Starts](starts.json) · [Sealed files](sealed.json) · [Held draw](transfer.json) · [Rows](index.json) · [Conditional bounds](summary.json) · [Winners and turnover](changes.npz) · [Independent verification](verification.json) · [Transactions](transactions.json)

## Matched construction evidence

The first 256 nominal combinations had minimum peaks of .756003, .701025, .754042 for A, B, C. With local support they reached .756003, .755841, .754042. Retaining one predecessor gave .764219, .755841, .759887. Each edge could clear individually in the full first table after local checks. No quartet could. A and B have independent streams. C uses A's basis and B's initialization. P relabels A. Repeated rows, offsets, combinations and replays do not estimate population rates.

| Search | Choices | Nominal minimum, all / locally clean | Nominal passes | After local displacement | With full crossings | Open / could pass / could beat winner |
|---|---|---:|---:|---:|---:|---:|
| [A](A/crossings.npz) | growth | .743436 / .743436 | 0/9 | 0/6 | 0/3 | 6 / 0 / 0 |
| [A](A/crossings.npz) | mixed | .741171 / .741171 | 0/8 | 0/6 | 0/2 | 6 / 0 / 0 |
| [A](A/crossings.npz) | reach | .746150 / .750031 | 0/9 | 0/9 | 0/2 | 7 / 0 / 0 |
| [B](B/crossings.npz) | growth | .731521 / .731521 | 1/9 | 0/6 | 0/1 | 8 / 0 / 0 |
| [B](B/crossings.npz) | mixed | .727748 / .727748 | 1/8 | 1/6 | 1/1 | 7 / 0 / 0 |
| [B](B/crossings.npz) | reach | .755006 / .755006 | 0/9 | 0/9 | 0/1 | 8 / 0 / 0 |
| [C](C/crossings.npz) | growth | .736943 / .736943 | 1/9 | 1/6 | 0/3 | 6 / 0 / 0 |
| [C](C/crossings.npz) | mixed | .736943 / .736943 | 1/8 | 1/6 | 0/2 | 6 / 0 / 0 |
| [C](C/crossings.npz) | reach | .750632 / .754042 | 0/9 | 0/9 | 0/2 | 7 / 0 / 0 |

The conditional comparisons share one unchanged choice. The mixed subset contains the other eight combinations. Passes include local support. The displacement column adds the displaced support checks to nominal scores. Only the next column includes all 150 scores. Both use the available subset as denominator. The last column concerns unfinished two-position choices under their observed lower bounds. A zero denominator gives no information.

| Start | Active sites | Anchor tags | Final tags | Two-position peak | Failures | Repaired / new | Unfinished among 280 / could pass / could beat winner |
|---|---|---|---|---:|---:|---:|---:|
| [A](A/search/response.json) | 1, 0 | 12, 5, 6, 11 | 12, 16, 6, 11 | .757064 → .750031 | 17 → 10 | 8 / 1 | 274 / 0 / 0 |
| [B](B/search/response.json) | 0, 3 | 12, 9, 6, 7 | 16, 9, 6, 21 | .768687 → .732763 | 8 → 0 | 8 / 0 | 278 / 0 / 0 |
| [C](C/search/response.json) | 1, 2 | 8, 5, 14, 7 | 8, 20, 14, 7 | .762588 → .748451 | 13 → 1 | 13 / 1 | 274 / 0 / 0 |

| Start | Tag, site | Intervention | Peak alone | Best across partners | Best with support | First loss of this edit |
|---|---|---|---:|---:|---:|---|
| [A](A/search/response.json) | 16, 1 | reach minus | .75003 | .74344 | .74344 | clear on both |
| [A](A/search/response.json) | 17, 0 | reach minus | .82058 | .74117 | .74117 | clear on both |
| [A](A/search/response.json) | 18, 1 | reach plus | .82026 | .74344 | — | curve_regularity_or_overlap |
| [A](A/search/response.json) | 19, 0 | reach plus | .80388 | .74117 | — | 14 minimized link0.1 |
| [A](A/search/response.json) | 20, 1 | branch | .84765 | .74117 | .74117 | clear on both |
| [A](A/search/response.json) | 21, 0 | branch | .74344 | .74344 | .74344 | clear on both |
| [A](A/search/response.json) | 22, 1 | join | .89905 | .75581 | — | 14 filtered space0 |
| [A](A/search/response.json) | 23, 0 | join | .75834 | .75834 | — | 14 filtered space1 |
| [B](B/search/response.json) | 16, 0 | reach minus | .80697 | .72775 | .72775 | clear on both |
| [B](B/search/response.json) | 17, 3 | reach minus | .75501 | .75048 | .75048 | clear on both |
| [B](B/search/response.json) | 18, 0 | reach plus | .83745 | .72775 | — | 14 minimized link0.1 |
| [B](B/search/response.json) | 19, 3 | reach plus | .76786 | .75048 | .75048 | clear on both |
| [B](B/search/response.json) | 20, 0 | branch | .75048 | .75048 | .75048 | clear on both |
| [B](B/search/response.json) | 21, 3 | branch | .73152 | .72775 | .72775 | clear on both |
| [B](B/search/response.json) | 22, 0 | join | .77260 | .77260 | — | 14 raw incidence |
| [B](B/search/response.json) | 23, 3 | join | .75420 | .75420 | — | 14 filtered space1 |
| [C](C/search/response.json) | 16, 1 | reach minus | .75455 | .75455 | .75455 | clear on both |
| [C](C/search/response.json) | 17, 2 | reach minus | .81329 | .73694 | .73694 | clear on both |
| [C](C/search/response.json) | 18, 1 | reach plus | .75063 | .75063 | — | curve_regularity_or_overlap |
| [C](C/search/response.json) | 19, 2 | reach plus | .81504 | .73694 | — | 14 minimized link0.0 |
| [C](C/search/response.json) | 20, 1 | branch | .73694 | .73694 | .73694 | clear on both |
| [C](C/search/response.json) | 21, 2 | branch | .75764 | .75764 | .75764 | clear on both |
| [C](C/search/response.json) | 22, 1 | join | .77992 | .77992 | — | 14 filtered space0 |
| [C](C/search/response.json) | 23, 2 | join | .78647 | .78647 | — | 14 filtered space0 |

The first three scores in each row concern nominal group comparisons. Each conditional minimum includes staying and four possible partner changes. A dash means no locally supported choice. The last column gives the earliest recorded physical, certification or optical objection on that edit, including the second placement when taken. Group support can fail on a different member.

* On A, reach alone could not clear 0–1 after local screening. Both the growth and the mixed nominal subsets had individual passing choices on every edge, with no common solution. Branching at 0 brought 0–1 to .661345 but raised 0–3 to .743436. The best mixed option brought 0–1 to .685103 and hit .741171 against the fixed fork on 1–3. That collision rose to .755429 on displacement. The two-position minimum used reach alone with ten failures. The mixed option had only three, a warning against treating peak and count as interchangeable.
* B's 0–3 anchor reached .768687. Branching at 3 alone gave .731521 nominally. The existing bend at 0 then lost quarter-probe support at 14 and 18 px minimized on displacement. Changing reach at 0 in addition gave .727748 nominally and .732763 over both positions. Its smallest local margin was .091072. This choice left a close second pair, 1–3 at .732525, up from .595754. The original 0–3 problem cleared the full audit. No other two-position choice could pass within the measured domains.
* C's two supported nominal options both used the same branch at 1, with and without reduced reach at 2. Both brought 1–2 below .701 and moved the peak to 0–1. The latter jumped from .581001 at the original two-position anchor to .736943 nominally after branching and .748451 at two positions. Changing 2 could do nothing about this new failure. Both choices survived the local displacement checks. The single edit won on local margin.
* For reach, the minimum with support on the originally selected edge alone was .750031, .755006 and .754042. Growth brought those individual minima to .661345, .699829 and .663076. Each free branch improved access somewhere, yet some made the joint choice worse. Five joined alternatives first lost the open-space probe at the 14 px filter. The other, [B tag 22](B/search/GALLERY.md), first lost raw incidence there. Their narrow joins and distorted openings are visible after minimization. A and C tag 18 had shortest edges of 1.446 and 1.448, below 1.5. Do not infer that a second cavity is impossible.

The unfinished lower bounds exclude a better two-position choice in these tables. They say nothing about unmeasured crossings with other earlier members, other edits, or an ordering reversal in the full audit. The nominal comparison holds starts, sites and coverage fixed. It changes material distribution and connectivity together. The second-position subsets have unequal coverage.

## Submitted groups and visual decision

| Review | Original axis | Ordinary peak / failures | Held peak / failures | Two axis resolutions | Support losses |
|---|---:|---:|---:|---:|---:|
| [A](A/GALLERY.md) · [search](A/search/GALLERY.md) | .748104 | .775841 / 2,549 | .762192 / 263 | .736016 / .740156 | 0 |
| [B](B/GALLERY.md) · [search](B/search/GALLERY.md) | .722221 | .763932 / 325 | .768461 / 221 | .707565 / .711015 | 10 |
| [C](C/GALLERY.md) · [search](C/search/GALLERY.md) | .728343 | .758058 / 566 | .755904 / 224 | .706031 / .710695 | 0 |
| [P](P/GALLERY.md) · [search](P/search/GALLERY.md) | .748104 | .775841 / 2,549 | .762192 / 263 | .736016 / .740156 | 0 |
| [H](H/GALLERY.md) · [search](H/search/GALLERY.md) | .903998 | 1.000000 / 39,210 | .999566 / 39,210 | .902297 / .905287 | 202 |

![A](A/controls.png)
![B](B/controls.png)
![C](C/controls.png)
![P](P/controls.png)
![H](H/controls.png)

| Visible failures | First five | First nine | Remaining | Held failures on ordinary passes |
|---|---:|---:|---:|---:|
| [A](A/A-guards.json) | 62 | 220 | 2,328 | 0 |
| [B](B/B-guards.json) | 11 | 48 | 277 | 109 |
| [C](C/C-guards.json) | 12 | 33 | 533 | 88 |
| [P](P/P-guards.json) | 62 | 220 | 2,328 | 0 |
| [H](H/H-guards.json) | 900 | 2,916 | 36,288 | 0 |

I reviewed the actual development and choice plates, the exported ink, generating curves, raw and minimized skeletons through all 33 placements and every ordinary and supplemental pair overlay. I reject all five submissions.

* [A](A/witnesses.png) has a line, a loop with a projection, a plain loop and a fork. The projection survives, but compression brings the loop onto the line at 18 px minimized, 1 → 0, offsets 11 → 31, transform 228. That pair accounts for 2,524 ordinary failures. The [fork](A/held-witnesses.png) accounts for the other 25 and becomes worst on the held grid. The axis result also depends on sampling, with one of two additional resolutions failing. [P](P/witnesses.png) reproduces A exactly after remapping, including winners and directions on both grids.
* [B](B/witnesses.png) shows the fork aligning with the neck and lower arc of a branched loop at 14 px raw, 1 → 3, offsets 3 → 5, transform 1013. All 325 ordinary and 221 held failures are on this pair. Independently, the open bend in slot 0 loses support after minimization nine times at 14 px and once at 24 px. The losses include incidence, a link, a knot and a signed excursion.
* [C](C/witnesses.png) is the strongest counterexample to a purely local explanation. Every required path, cavity and junction survives. All 566 ordinary and 224 held failures are on 0–1. At 14 px raw the branched loop aligns with the fork, 1 → 0, offsets 3 → 32, transform 1034. The [held overlay](C/held-witnesses.png) changes the offsets and transform. The visible bend also reaches .739580 against the fork on the held grid. No margin inferred from just two positions can establish transfer.
* In [H](H/witnesses.png), near-straight simplified strokes overlap. The [exact check](H/H-guards.json) finds an actual translation copy at 18 px minimized, slots 0 and 2 at 24 and 22. The fresh historical linear model has rank 16, no flat columns, nonadditivity .069812 and maximum forecast error .050483. A has lower similarity on all 39,210 rows on both grids. Ordinary winners changed on 36,804 rows including 16,754 directions. One matched comparison of whole methods cannot isolate the cause.

## Execution and next decision

Attempt one used public GitHub-hosted Ubuntu 24.04 x64, image 20261129.29.1, Python 3.13.5, locked wheels, filter library and fonts. Checked source and direct request and archive parents, 753 pins, runtime provenance including 630 Python files, 305 tests in 63.209 s, 489 s measurement, 257 files and 39,291,731 bytes including the 256-entry manifest. The 07:28:46, 07:30:47 and 07:30:49 UTC commitments agree with the starts, all 44 sealed files and the held draw. The four denial controls passed. Replay matched responses and pixels exactly.

| Arm | Search / replay s | Child high water KiB | Primary / restart s | Cache hits | Ordinary / held field transformations |
|---|---:|---:|---:|---:|---:|
| [A](A/measurement.json) | 20.45 / 20.48 | 2,555,356 | 59.05 / 56.69 | 98 | 96,424,800 / 15,427,968 |
| [B](B/measurement.json) | 20.75 / 20.82 | 2,555,356 | 72.77 / 71.92 | 17 | 120,171,600 / 19,227,456 |
| [C](C/measurement.json) | 20.67 / 20.73 | 2,555,356 | 66.87 / 64.66 | 31 | 115,866,000 / 18,538,560 |
| [P](P/measurement.json) | 20.48 / 20.62 | 2,555,356 | 58.33 / 58.19 | 98 | 96,424,800 / 15,427,968 |
| [H](H/measurement.json) | 17.59 / 17.61 | 2,841,732 | 51.20 / 46.64 | 129 | 88,501,200 / 14,160,192 |

| Independent checks | Ordinary transform ties | Held transform ties | Near direction ties | Ordinary / held / density disagreement |
|---|---:|---:|---:|---:|
| [A](A/restart.json) | 15,476 / 20,642 | 11,583 / 11,583 | 0 / 0 | 9.99e-16 / 1.22e-15 / 8.88e-16 |
| [B](B/restart.json) | 6,982 / 15,724 | 0 / 0 | 0 / 0 | 9.99e-16 / 7.22e-16 / 2.11e-15 |
| [C](C/restart.json) | 6,657 / 13,339 | 0 / 0 | 85 / 0 | 1.22e-15 / 9.99e-16 / 7.77e-16 |
| [P](P/restart.json) | 15,476 / 20,642 | 11,583 / 11,583 | 0 / 0 | 9.99e-16 / 1.22e-15 / 8.88e-16 |
| [H](H/restart.json) | 13,527 / 22,245 | 5,148 / 5,148 | 5 / 1 | 7.77e-16 / 7.77e-16 / 9.99e-16 |

Search memory is the cumulative child high-water mark through replay. Each grid and calculation used 796 point requests. Transform ties are exact / within 1e−12 in each direction. Near direction ties are ordinary / held. Errors are rounded maxima over directional scores, dense maxima and selected witnesses, with the two axis resolutions listed separately.

Each poll used 35 renders and 1,294 two-direction comparisons. H used 36 and 1,050. Each comparison used all 1,200 original transforms. Replay and restart included, 352 development and 1,320 audit renders produced 5,016 masks of each kind. Dense independent verification covered 392,100 indexed rows including the separate held grid, 784,200 directional maxima and 784,200 selected witnesses. Both additional axis samplings used 28,800 directed values together per calculation per submission. Restart pixels and flags agreed. Disagreement stayed below 2.2e−15. The physical pipeline and guard definitions are shared. Topology, physical and legacy checks and two-way region registration produced no additional veto. Preserve H's exact copy and all other failures.

Every rejected transaction restored the original empty bytes. This is initialization with no valid nonempty predecessor. Retire every stream, state, option and combination. No protected progress, human or width inference.

Keep free growth and reach reduction in competition. Use the work spent on failed joins and positive reach to **measure the revised group before deciding which members to change next**. Reconsider all rivals and permit simultaneous displacement of previously clear members. Compare keeping them fixed on the same evidence. Test predicted against measured change, including newly active alignments and extraction losses, before the unchanged independent audit. No response to held data and no second submission.
