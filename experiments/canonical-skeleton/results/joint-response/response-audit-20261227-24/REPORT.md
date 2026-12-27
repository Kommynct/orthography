# E2 · Earlier options helped, then the distinguishing feature failed

[Protocol](https://github.com/Kommynct/orthography/blob/3cd15f7c407f8771917bf0aa87fbb04de0d80745/experiments/canonical-skeleton/CROSS_ROUND_SEARCH.md) · [Source](https://github.com/Kommynct/orthography/commit/3cd15f7c407f8771917bf0aa87fbb04de0d80745) · [Request](https://github.com/Kommynct/orthography/commit/8f7ae08a0291cb245a790bdb52146f0e284affac) · [Run 52070445374](https://github.com/Kommynct/orthography/actions/runs/52070445374) · [Archive](https://github.com/Kommynct/orthography/commit/67be4eb1aa84c5d22f0ddc977dc8e1df7a39f72a) · [Manifest](SHA256SUMS) · [Tests](tests.log) · [Runtime and inputs](provenance.txt)

**Keep four from empty open.** On one crossed start the full table found two quartets with no nominal defect. Restricting each step to one predecessor lost both. Both depended on one bend that failed at the second position. On the two independent starts the complete table lacked a single supported quartet meeting all nominal comparisons. Even perfect selection among these proposals cannot solve those starts. All five submitted results rolled back.

[Empty bytes](empty.json) · [Starts](starts.json) · [Sealed submissions](sealed.json) · [Held transforms](transfer.json) · [Row index](index.json) · [Search and measurement](summary.json) · [Turnover](changes.npz) · [Independent verification](verification.json) · [Decisions](transactions.json)

## What the constructor could reach

Each search began at one collective activation. These are exact conditional bounds on 625 nominal combinations per arm. “Supported” here includes only the development checks and the stated views. A row passes at or below .74 in float64. A minimum ignoring support is a diagnostic only. The predecessor comparison reuses exactly the same directions and scores. It cannot predict the response of a new trajectory.

| Development trace | Lowest peak without vetoes | Lowest with vetoes | With one predecessor | Score-clear / also supported | Also supported after displacement | Selected two-position peak |
|---|---:|---:|---:|---:|---:|---:|
| [A](A/search/response.json) | .695875 | .813334 | .813334 | 6 / 0 | 0 | .818839 |
| [B](B/search/response.json) | .728630 | .745281 | .770297 | 6 / 0 | 0 | .774985 |
| [C](C/search/response.json) | .693718 | .720792 | .791667 | 7 / 2 | 0 | .812547 |

In [A](A/crossings.npz) and [B](B/crossings.npz) all six rival pairs have individually compatible choices with local support. None share a consistent assignment. In [C](C/crossings.npz) the 144 locally clean combinations fell to 96 after checking support again on the displaced subset. Both nominal successes required tag 13. Its margins fell from .275 to −.361. The first loss was on the first quarter of the path at 14 px after minimization. The last quarter and two interior knots also lost support. The second view correctly excluded both combinations. No held challenge affected this choice.

Omitting either inflation or branching from the measured table removed every score-clear group. Omitting the mean turn removed C's two supported opportunities. The reversing wave added no locally usable option in A, B or C. All twelve such changes lost physical evidence along the path. These omissions hold all other probes fixed. No inference about necessity in the full geometry space follows.

The four finalists in each search retained **both** endpoints of the winning group's worst development comparison. Those tags were 12 and 7 in A, 4 and 15 in B, 2 and 7 in C. Two of the four choices per start also repeated nearly identical structures on the remaining pair, peaking above .97. The repeated edge has a cached score but these choices cannot eliminate its deficit. Keep earlier options. Spend new proposals on the physical cause of lost support and on changing the incompatible pair. Measure the conditional gain over the retained options, the first loss at each new position and remaining barriers before choosing. Reallocate existing work. Do not replay the starts, impose roles or import the apparent best quartet.

## Actual submissions

Each panel has 39,210 indexed comparisons. Density peaks use two independent axis resolutions. Support losses count failed combinations of identity, placement, size and extraction.

| Start and review | Axis peak | Ordinary peak / failures | Held peak / failures | Density | Support losses |
|---|---:|---:|---:|---:|---:|
| [A](A/GALLERY.md) · [development](A/search/GALLERY.md) | .747112 | .841160 / 6,604 | .840232 / 6,885 | .756138 / .756403 | 0 |
| [B](B/GALLERY.md) · [development](B/search/GALLERY.md) | .741279 | .980167 / 1,809 | .981529 / 1,803 | .736154 / .734366 | 9 |
| [C](C/GALLERY.md) · [development](C/search/GALLERY.md) | .786029 | .840196 / 6,688 | .845280 / 6,460 | .780519 / .783875 | 47 |
| [P](P/GALLERY.md) · [development](P/search/GALLERY.md) | .747112 | .841160 / 6,604 | .840232 / 6,885 | .756138 / .756403 | 0 |
| [H](H/GALLERY.md) · [development](H/search/GALLERY.md) | .881930 | .999845 / 39,210 | .999050 / 39,210 | .893008 / .896549 | 379 |

![A](A/controls.png)
![B](B/controls.png)
![C](C/controls.png)
![P](P/controls.png)
![H](H/controls.png)

I inspected the proposal groups, complete choice plates, exports, generating axes, raw and minimized views, placement panels and overlay witnesses. I reject all five. The first five, first nine and remaining visible failures in A, B and C were 151 / 490 / 6,113, 57 / 175 / 1,633 and 155 / 501 / 6,186 respectively. Each also has one failing axis. The supplemental transforms break 286, 394 and 109 additional ordinary passes respectively.

* [A](A/A-guards.json) is the strongest evidence against a purely local explanation. Every required feature survived all positions. At [14 px minimized](A/witnesses.png), transform 216 compresses 3 at offset 4 onto the shallow arc of 0 at 19. This pair contributes 6,526 failures. The fork competes with 0 in 76 rows and with 3 in two. [P](P/crossings.npz) exactly reproduces A's selected geometry, pixels, directional scores, winners and flags after reversing the permutation on both grids.
* [B](B/B-guards.json) clears both extra axis samples while failing the original axis. At offsets 8 and 17 the [14 px minimized view](B/B-audit-minimized.png) loses the stem on 0. The [overlay](B/witnesses.png) matches 1 at offset 31 to 0 at 17 under transform 893. That pair fails 156 times. The other 1,653 are on 0–3. The return on 3 loses evidence in seven minimized views starting with a quarter probe at offset 7.
* [C](C/C-guards.json) has 6,435 failures on 2–3, worst [24 px minimized](C/witnesses.png) at offsets 26 and 20 under transform 203. The fork competes with 2 and 3 on 217 and 36 rows respectively. The reduced bend loses a signed excursion in 15 views. The filtered opening probe on 3 fails at 16 positions at 14 px affecting both extractions, including (.05, 0), despite unchanged component and hole counts. C against A and B shows conditional sensitivity to initialization and tangent basis.
* [H](H/H-guards.json) lost every comparison on both panels. Several strokes [reduce to lines](H/witnesses.png). The [historical response](H/search/response.json) had rank 16 with no flat columns, nonadditivity .072526 and maximum absolute forecast error .055815. A scores below H on every comparison on both panels. Ordinary witnesses change on 38,474 rows and direction on 19,500. This is one matched whole-method comparison from a shared activation. No isolated cause or general superiority follows.

## Execution and evidence

The public GitHub-hosted x64 Ubuntu 24.04 runner used image 20261129.29.1, Python 3.13.5 and locked libraries and fonts on attempt one. Source, direct request and archive ancestry, 742 pins, provenance including 625 Python files, 297 tests in 47.330 s, 356 experiment seconds, 257 files and 41,430,468 bytes including the 256-entry manifest checked. The start commitment, 44-file seal and fresh 192-transform draw match the log in order. Isolates passed all four denial controls. Replays matched the exact responses and development pixels.

Each poll used 35 renders and 1,284 comparisons including 13 displaced edges. H used 36 and 1,050. Each comparison used both directions over 1,200 transforms. First invocations took 13.51–14.00 s. Peak cumulative child high-water mark was 2,842,600 KiB. Replay and restart included, 352 development and 1,320 submission renders produced 5,016 masks of each kind. Each arm and grid had 796 input requests per calculation. Hits were 42, 28, 44, 42 and 97 in A, B, C, P, H order. Ordinary / held field transformations were 112,560,000 / 18,009,600 for A and P, 116,786,400 / 18,685,824 for B, 111,996,000 / 17,919,360 for C and 97,210,800 / 15,553,728 for H. Primary / restart seconds in arm order were 45.86 / 43.35, 48.93 / 45.71, 46.05 / 43.28, 45.84 / 43.47 and 38.87 / 36.85. Axis sampling added 28,800 directional scores per arm per calculation.

Ordinary exact / near transform ties within directions were 7,339 / 14,148 for A and P, 6,021 / 11,648 for B, 5,808 / 12,807 for C and 6,888 / 13,227 for H. Only H has held ties, 1,485 / 1,485. No near direction ties on either grid. Independent dense maxima and selected-score verification covered 392,100 rows and 784,200 directions. Disagreement below 3.22e−15 and identical flags. The physical pipeline and guard definitions are shared. Local physical and legacy guards, export topology, supported axis and region separation did not veto the submissions. Similarity alone rules out every one.

The [empty checkpoint](empty.json) was restored byte for byte on every rejection. Initialization has no valid nonempty predecessor. No protected progress, feasible group, population estimate, reading or width claim. Retire all exposed streams, edits, combinations and results.
