# E22a · The right member changed and the conflict survived

[Protocol](https://github.com/Kommynct/orthography/blob/e96364caa07fb60b2b1fbe6d7f86a5e48e853e35/experiments/canonical-skeleton/REPAIR_FIXTURE.md) · [Source](https://github.com/Kommynct/orthography/commit/e96364caa07fb60b2b1fbe6d7f86a5e48e853e35) · [Request](https://github.com/Kommynct/orthography/commit/f3e67b40875defa3db8c717ee78832449c35caef) · [Run 52132111969](https://github.com/Kommynct/orthography/actions/runs/52132111969) · [Archive](https://github.com/Kommynct/orthography/commit/bf2499c4fbd0b0a174f434f6c7ecfe0049628f16)

[Decision rules](../../../REPAIR_TARGETS.md) · [Original fixture failure](../response-audit-20261227-50/REPORT.md) · [All interventions and results](targets.json) · [Verification](verification.json)

**Change how the paths move. Keep the ability to change several members together.** In all ten qualifying failures, at least one direct edit reached a smallest set of implicated members, preserved local support and left a veto between the same two slots. In four other cases restricting the edit to a smallest set would have discarded a passing alternative. In one it would have discarded every passing alternative in the immediate comparison. Both predictions held. This result concerns exposed development choices only. No new candidate or qualification.

## What the comparison measures

Each pivot is the group chosen before the final edit. Its four members and four actual alternatives give sixteen combinations. A direct edit acts on the exact parent in the pivot. A replacement acts on a different previously available program in that slot. A cover touches every known failure. Only the unchanged members and their mutual comparisons can carry over. A changed endpoint owes fresh measurements against every rival.

All 27 pivots were fully measured, locally intact and free of duplicates. Twelve already passed development. Of the other fifteen, five had a passing alternative in the sixteen. The ten below had none. A known veto was available for every unsuccessful combination in these blocks. A group elsewhere in the 625 can still pass. P is a relabeling control throughout.

| Start | Failing tags before change | Smallest choices | What happened after replacing just the indicated endpoint |
|---|---|---|---|
| E12 A | 5–12 | 5 or 12 | 5 still conflicted. 12 lost local support. |
| E12 B | 14–15 | 14 or 15 | 14 still conflicted. 15 lost local support. |
| E14 B | 7–8 | 7 or 8 | 7 moved the conflict. 8 kept it and introduced another. |
| E17 A | 12–14 | 12 or 14 | 12 lost local support. 14 still conflicted. |
| E17 C | 12–14 | 12 or 14 | Same outcome as A. A different group ultimately passed the full C audit. |
| E18 A | 9–12 | 9 or 12 | Both direct edits kept the conflict. |
| E18 B | 11–13 | 11 or 13 | A replacement from 7 moved it. Directly editing 13 kept it and introduced another. |
| E21 A | 8–14 | 8 or 14 | Both direct edits kept the conflict. |
| E21 B | 9–12 | 9 or 12 | A replacement from 5 moved it. Directly editing 12 kept it. |
| E21 C | 8–14 and 14–15 | 14 | Both conflicts remained. |

The threshold was at least half. Ten of ten met it and zero lacked a direct minimum edit. This is an existence test within each block. It does not say every change failed the same way. E14 B illustrates why every rival matters even after an apparent repair. Correlated families, different policies and crossed starts preclude a population estimate.

## Why the smallest change is a diagnostic

| Start with a failing pivot and at least one passing substitution | Passes in sixteen | Lost by allowing only a smallest set | Left |
|---|---:|---:|---:|
| E13a A | 1 | 0 | 1 |
| E13a C | 2 | 1 | 1 |
| E15 A | 4 | 3 | 1 |
| E18 C | 2 | 2 | 0 |
| E20 C | 2 | 1 | 1 |

In [E18 C](../response-audit-20261227-45/C/search/GALLERY.md) the pivot 12 9 6 7 failed 6–9 and 9–12. Changing their common endpoint 9 left a veto. **Keeping 9 and changing both neighbors** produced 16 9 18 7. Also changing the previously clear 7 gave 16 9 18 19. Both pass development. Both remain unaudited. The actual submission was 8 13 18 7 and failed. The other starts retained at least one immediate pass under the restriction. [E13a C](../response-audit-20261227-40/C/search/GALLERY.md) also cautions against requiring a direct edit. Both passing changes use a different source for the slot occupied by 13.

The two measures of remaining work differ. [E20 A](47-A.json) has 15 fully supported groups. Another 26, 29 and 10 have no known veto but require respectively one, two and at least three members to be set aside to obtain a fully measured remainder. These 65 groups need evidence. They need not require any geometric change. [E21 B](48-B.json) has no complete pass and three groups without known vetoes. Two require setting aside two members and the third more than two. A further displacement and incident scores could still settle each one without editing. Record both bounds, missing views and missing units separately. No unaudited choice replaces a submission.

## All groups and original visual evidence

Entries give supported development passes in the sixteen and in all 625. Each file includes the original 256-group prefix and final 625, all defects, missing costs, minimum sets and traversal counts. The [intervention log](targets.json) includes all substitutions from each pivot, alternatives for every earlier fully measured clean failing group, and both count matrices. The last column links the original audited submissions including rejections and H. The original galleries and controls remain authoritative. There are no new images.

| Study | A | B | C | Relabeled table | Original galleries |
|---|---:|---:|---:|---|---|
| [E11](../response-audit-20261227-37/REPORT.md) | [2 / 4](37-A.json) | [2 / 4](37-B.json) | [2 / 7](37-C.json) | [P](37-P.json) | [A](../response-audit-20261227-37/A/GALLERY.md) · [B](../response-audit-20261227-37/B/GALLERY.md) · [C](../response-audit-20261227-37/C/GALLERY.md) · [P](../response-audit-20261227-37/P/GALLERY.md) · [H](../response-audit-20261227-37/H/GALLERY.md) |
| [E12](../response-audit-20261227-38/REPORT.md) | [0 / 0](38-A.json) | [0 / 0](38-B.json) | [1 / 3](38-C.json) | [P](38-P.json) | [A](../response-audit-20261227-38/A/GALLERY.md) · [B](../response-audit-20261227-38/B/GALLERY.md) · [C](../response-audit-20261227-38/C/GALLERY.md) · [P](../response-audit-20261227-38/P/GALLERY.md) · [H](../response-audit-20261227-38/H/GALLERY.md) |
| [E13a](../response-audit-20261227-40/REPORT.md) | [1 / 2](40-A.json) | [3 / 7](40-B.json) | [2 / 4](40-C.json) | [P](40-P.json) | [A](../response-audit-20261227-40/A/GALLERY.md) · [B](../response-audit-20261227-40/B/GALLERY.md) · [C](../response-audit-20261227-40/C/GALLERY.md) · [P](../response-audit-20261227-40/P/GALLERY.md) · [H](../response-audit-20261227-40/H/GALLERY.md) |
| [E14](../response-audit-20261227-41/REPORT.md) | [2 / 3](41-A.json) | [0 / 2](41-B.json) | [4 / 6](41-C.json) | [P](41-P.json) | [A](../response-audit-20261227-41/A/GALLERY.md) · [B](../response-audit-20261227-41/B/GALLERY.md) · [C](../response-audit-20261227-41/C/GALLERY.md) · [P](../response-audit-20261227-41/P/GALLERY.md) · [H](../response-audit-20261227-41/H/GALLERY.md) |
| [E15](../response-audit-20261227-42/REPORT.md) | [4 / 5](42-A.json) | [2 / 5](42-B.json) | [12 / 16](42-C.json) | [P](42-P.json) | [A](../response-audit-20261227-42/A/GALLERY.md) · [B](../response-audit-20261227-42/B/GALLERY.md) · [C](../response-audit-20261227-42/C/GALLERY.md) · [P](../response-audit-20261227-42/P/GALLERY.md) · [H](../response-audit-20261227-42/H/GALLERY.md) |
| [E17](../response-audit-20261227-44/REPORT.md) | [0 / 2](44-A.json) | [2 / 6](44-B.json) | [0 / 2](44-C.json) | [P](44-P.json) | [A](../response-audit-20261227-44/A/GALLERY.md) · [B](../response-audit-20261227-44/B/GALLERY.md) · [C](../response-audit-20261227-44/C/GALLERY.md) · [P](../response-audit-20261227-44/P/GALLERY.md) · [H](../response-audit-20261227-44/H/GALLERY.md) |
| [E18](../response-audit-20261227-45/REPORT.md) | [0 / 0](45-A.json) | [0 / 3](45-B.json) | [2 / 5](45-C.json) | [P](45-P.json) | [A](../response-audit-20261227-45/A/GALLERY.md) · [B](../response-audit-20261227-45/B/GALLERY.md) · [C](../response-audit-20261227-45/C/GALLERY.md) · [P](../response-audit-20261227-45/P/GALLERY.md) · [H](../response-audit-20261227-45/H/GALLERY.md) |
| [E20](../response-audit-20261227-47/REPORT.md) | [12 / 15](47-A.json) | [12 / 15](47-B.json) | [2 / 2](47-C.json) | [P](47-P.json) | [A](../response-audit-20261227-47/A/GALLERY.md) · [B](../response-audit-20261227-47/B/GALLERY.md) · [C](../response-audit-20261227-47/C/GALLERY.md) · [P](../response-audit-20261227-47/P/GALLERY.md) · [H](../response-audit-20261227-47/H/GALLERY.md) |
| [E21](../response-audit-20261227-49/REPORT.md) | [0 / 0](48-A.json) | [0 / 0](48-B.json) | [0 / 0](48-C.json) | [P](48-P.json) | [A](../response-audit-20261227-48/A/GALLERY.md) · [B](../response-audit-20261227-48/B/GALLERY.md) · [C](../response-audit-20261227-48/C/GALLERY.md) · [P](../response-audit-20261227-48/P/GALLERY.md) · [H](../response-audit-20261227-48/H/GALLERY.md) |

## Progress toward eight and difficulty

* **Feasibility is established on isolated starts.** E11, E12 and E17 verified C from empty with independent restart and visual review. E17 C reached .716745 in development, .733239 ordinary and .723320 unseen against .74. Its immediate block had zero passes. Two groups elsewhere were available. Preserving earlier options mattered. These are distinct experiments and archived evidence only.
* **The project can rule out some proposed fixes.** All six slot pairs could pass separately in E12 A and B and E21 A and C. Known vetoes nevertheless excluded all 625 combinations in each. Selection on those tables cannot deliver a pass. E14's richer physical readings missed failed turns. E16 found little reach for a third displacement at the expense of earlier choices. E19 and E20 protected sharing of exact comparisons and saved work. The additional purchase in E20 completed no new group.
* **The constructor gained real geometric reach.** E13a recovered an end lost to pruning. E18 controlled actual filled area and made a new branched relationship available. In [E21 C](../response-audit-20261227-49/REPORT.md#c) every physical view survived, yet the simple fork against the expanded structure failed 575 ordinary rows. The A crossing improved from .750895 to .749904 after the mixed member changed scale. It still failed in development and the submitted group reached .804017. Shifting every tip together can leave the decisive relative geometry intact. A different weakness persists in E20 A, where similarity cleared and two fitted bends failed.
* **The next step is hard.** Use the actual aligned overlap on each path to change relative directions and spacing within a member while preserving length, attachments, cavity clearance, ink and support. Measure whether the same pair clears, the conflict moves, a physical loss appears or a complete joint alternative becomes available. Preserve the parents, moves of clear members and all rivals. Compare withholding the new tags on identical observations. Separate development effects from full audit, and bind this diagnosis to future verified tables. Do not shrink turns again to remove a warning that can disappear along with the required depth.
* **The exit is reproducibility.** Require one frozen constructor from empty to pass independent A and B, crossed C and exact P numerically and visually, including both grids, independent restart, history and rollback, plus fresh matched H evaluation. None has done so. Eight then has 28 rival pairs versus six here. A five-choice enumeration grows from 625 to 390,625 at eight. Conflict branching can bound the work to find sets of at most two endpoints in a fixed group, at most seven visited nodes per version here. It does not solve selection across all groups. Larger scales need verified bounds and full final coverage. No defensible run count, success probability or date follows. Sixteen, 36, assignment and reading, separate independent qualification and authorized human evidence remain ahead. Speed, accuracy, comprehension and sustained comfort each need evidence before narrowing the shared advance.

## Execution and controls

[Tests](tests.log) · [Provenance](provenance.txt) · [Progress](progress.jsonl) · [Sums](SHA256SUMS) · [Inputs](../../../repair-sources.json) · [Independent code](../../../verify_repair_targets.py)

Verified public GitHub-hosted job 161201175794 on Linux X64 Ubuntu 24.04 image 20261129.29.1, attempt one, contents write only, pinned actions, Python 3.13.5, locked wheels and all three font hashes. 913 pins plus request, workflow and inventory, 916 recorded hashes. All 424 tests across 87 modules in 85.014 s, including the corrected two pass identities, missing 4–9, failed 5–16 and rejection of the original wrong total. Study 4.142 s internally, 71,856 KiB peak. Direct archive child with 43 files plus manifest. Verified target digest and all 36 group digests against that manifest.

Nine exposed experiments, 36 tables, 31,716 groups including the two purchase stages, 1,014,912 exhaustive subset checks. Reversed later purchases in the independent arrays, checked the prefix, local flags, orientation, missing positions, exact amounts and every minimum set. A and P exact after relabeling for all nine including edit sources. The original -48 measurements and -49 sealed recovery count once. Original dense audit and search parity verified in the source reports. No new draw, projection, fit, scoring, transaction, protected access or formal change. Stage 4 open.
