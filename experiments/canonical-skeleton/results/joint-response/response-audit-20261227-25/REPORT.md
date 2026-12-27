# E3 · A successful two-position screen failed the wider audit

[Protocol](https://github.com/Kommynct/orthography/blob/5e03f3bdd3498d08aea8b22d349c97b000618c9e/experiments/canonical-skeleton/ACTIVE_PAIR.md) · [Source](https://github.com/Kommynct/orthography/commit/5e03f3bdd3498d08aea8b22d349c97b000618c9e) · [Request](https://github.com/Kommynct/orthography/commit/3dcc19cb6e39cae6bae9219cfd874938002c9974) · [Run 52072577897](https://github.com/Kommynct/orthography/actions/runs/52072577897) · [Archive](https://github.com/Kommynct/orthography/commit/763f093fbcac0bf8cee866fe1dcf97dde60811bd) · [Manifest](SHA256SUMS) · [Tests](tests.log) · [Runtime and inputs](provenance.txt)

**Keep Stage 4 open.** On A, two changes together cleared all 150 development comparisons with measured local support. Neither change alone could do that. At full coverage the same pair failed 112 times. No incomplete option in the tested table could beat the selected two-position objective on any start. This points to a need for different reachable geometry with more physical margin. It leaves open the possibility of better full-audit results from a worse development choice. No substitute submission was tested.

[Empty](empty.json) · [Starts](starts.json) · [Seal](sealed.json) · [Held draw](transfer.json) · [Row index](index.json) · [Results and bounds](summary.json) · [Turnover](changes.npz) · [Independent verification](verification.json) · [Transactions](transactions.json)

## Where the gain came from

Each row gives the smallest nominal peak with local support in the specified subset, then the actual two-position choice. The intervention sites are in incoming contrast order. Staying, moving the first or second site only, and moving both cover 1, 4, 4 and 16 combinations. Each development pair has one generating-axis comparison plus six optical channels, with independent position crossings. The ceiling is .74 without rounding.

| Search | Sites | Stay | First | Second | Both | Two-position anchor → selected | Failures out of 150 |
|---|---|---:|---:|---:|---:|---|---:|
| [A](A/search/response.json) | 2, 0 | .789037 | .794112 | .763529 | .739508 | .789037 → .739508 | 28 → 0 |
| [B](B/search/response.json) | 3, 0 | .973082 | .745824 | .741328 | .931893 | .979016 → .745824 | 25 → 1 |
| [C](C/search/response.json) | 2, 0 | .784587 | .788834 | .763845 | .737098 | .795183 → .751653 | 24 → 4 |

The first 256 choices reached minima of .664588, .707727, .689255 without local checks. All three minima disappeared with those checks. Keeping one predecessor yielded .851244, .973082, .848721. In the 25-choice block, dropping local checks improved only A's second-only minimum, to .751855. Individual edge minima in order 01, 02, 03, 12, 13, 23 were identical with and without nominal vetoes in each block.

| Start | 01 | 02 | 03 | 12 | 13 | 23 | Locally clean choices |
|---|---:|---:|---:|---:|---:|---:|---:|
| [A](A/crossings.npz) | .412333 | .739508 | .522066 | .522370 | .351381 | .639761 | 15 |
| [B](B/crossings.npz) | .380430 | .528517 | .647964 | .602255 | .361536 | .509273 | 20 |
| [C](C/crossings.npz) | .398339 | .737098 | .502971 | .493408 | .340604 | .622501 | 20 |

* **A** needed the fourth step. The nested minima were .769084, .756014, .741735 and .739508. Only tags 17, 5, 22, 11 passed nominally. They survived displacement with just .000492 of score clearance. The method restored 28 development failures and introduced none. The passive pair stayed identical.
* **B** shows why changing both endpoints indiscriminately fails. The active conflict was between two closed paths. Changing both added a tip to each and kept every such combination above .93. All six pairs could pass individually but were incompatible together. The best nominal option stayed at .741328 through refinement and rose to .752319 on displacement. Moving the other endpoint instead resolved 25 rows and lost one generating-axis pass on 2–3. Its smallest support margin was .004610.
* **C** first cleared the nominal comparisons twice at the third step. Refinement added no further nominal solution. Tag 21 lost a quarter probe, a signed excursion and a knot at 14 px minimized on displacement. The surviving combination with tag 20 then scored .752767 against the formerly clear fork. The refined option won with four failures despite the runner-up's three, consistent with minimax ranking. It repaired 21 and lost one. A and C chose corresponding tags despite the change in initialization. C and B differed under a change in tangent basis.

Of 280 nominal groups per poll, 274, 275 and 275 respectively lacked complete two-position scores, including 19, 20 and 20 in the new block. Independent reconstruction of every lower bound excluded both a further passing group and an improvement to the winner among all unfinished groups. Their best bounded peaks were .789037, .774175 and .764696. These are finite table results. They exclude neither untested combinations across blocks nor reversal elsewhere in the 33-position audit.

## All submissions rejected

Each grid contains 39,210 indexed rows per submission. Axis gives the original sampling on the ordinary grid. Density gives both additional axis samplings. Losses count identity, placement, size and extraction together.

| Review | Axis | Ordinary peak / failures | Held peak / failures | Density | Losses |
|---|---:|---:|---:|---:|---:|
| [A](A/GALLERY.md) · [search](A/search/GALLERY.md) | .739508 | .762531 / 112 | .769815 / 165 | .723447 / .724958 | 3 |
| [B](B/GALLERY.md) · [search](B/search/GALLERY.md) | .745824 | .982738 / 442 | .986433 / 545 | .745130 / .748147 | 19 |
| [C](C/GALLERY.md) · [search](C/search/GALLERY.md) | .743066 | .770772 / 89 | .779781 / 138 | .727244 / .729329 | 4 |
| [P](P/GALLERY.md) · [search](P/search/GALLERY.md) | .739508 | .762531 / 112 | .769815 / 165 | .723447 / .724958 | 3 |
| [H](H/GALLERY.md) · [search](H/search/GALLERY.md) | .919462 | .998748 / 39,210 | .998568 / 39,210 | .926850 / .929552 | 173 |

![A](A/controls.png)
![B](B/controls.png)
![C](C/controls.png)
![P](P/controls.png)
![H](H/controls.png)

I reviewed the development groups and choice plates, exported ink, generating axes, raw and minimized panels at every placement, and both sets of pair overlays. I reject all five. First five / first nine / outer visible failures on A, B and C were 5 / 22 / 90, 6 / 29 / 412 and 7 / 13 / 75. The held grid broke 80, 166 and 74 additional ordinary passes.

* [A](A/A-guards.json) and [C](C/C-guards.json) have distinct silhouettes in ink. The bend shifts towards an angle on minimization. It loses incidence or link and knot support at some placements. All 112 A failures and 86 of C's 89 are on 0–2. Both worst overlays compress the bend against the attached loop at 24 px minimized. [A](A/witnesses.png) has offsets 11 → 21 and transform 1028. [C](C/witnesses.png) has 11 → 0 and transform 980. C also lost three 2–3 comparisons. A's original axis fails on the held grid at .741195. [P](P/witnesses.png) reproduced A's geometry, pixels, scores, flags and winners exactly after remapping on both grids.
* [B](B/B-guards.json) loses incidence as early as raw at 14 px. [After minimization](B/witnesses.png) the short projection vanishes, leaving almost identical loops at offsets 2 → 19 under transform 318. The 0–3 pair fails 133 times. The other 309 failures are on [2–3](B/pair-2-3.png), up to .774701. B passes the held original axis at .738701 but fails both additional resolutions.
* [H](H/H-guards.json) has several [nearly coincident lines](H/witnesses.png) after simplification. Its fresh linear model had rank 16 with no flat columns, nonadditivity .077329 and maximum absolute forecast error .077987. From the same collective activation A had lower scores on all rows on both grids. All 39,210 ordinary winners changed, including 27,817 direction changes. This is one matched comparison of whole methods, with different use of their common limits.

## Execution and limits

Attempt one ran on a public GitHub-hosted Ubuntu 24.04 x64 CPU, image 20261129.29.1, Python 3.13.5 and locked packages and fonts. Checked direct ancestry, 748 pins, provenance including 628 Python files, 301 passing tests in 54.583 s, 414 s experiment, 257 files and 41,635,825 bytes including the 256-entry manifest. Commitments in order at 07:06:09, 07:07:42 and 07:07:44 UTC cover starts, 44 sealed files and the supplemental draw. All four denial controls passed in isolation. Replay matched responses and development pixels exactly.

Polls used 35 renders and 1,294 comparisons each, H used 36 and 1,050. Each comparison included both directions and 1,200 transforms. First invocations took 13.97–16.30 s. Peak child high-water mark was 2,842,292 KiB. Replay and restart included, 352 development and 1,320 submission renders produced 5,016 masks per extraction. Each of 796 requests per arm and grid per calculation used only its own cache. Hits in A, B, C, P, H order were 35, 30, 27, 35, 98. Ordinary / supplemental field transformations per calculation were 114,646,800 / 18,343,488 for A and P, 116,220,000 / 18,595,200 for B, 117,080,400 / 18,732,864 for C and 96,434,400 / 15,429,504 for H. Primary / restart seconds in arm order were 55.90 / 54.06, 55.50 / 53.31, 56.48 / 54.19, 55.78 / 54.19 and 43.11 / 36.78.

Ordinary within-direction exact / near transform ties were 6,018 / 12,157 for A and P, 5,392 / 11,011 for B, 5,419 / 11,574 for C and 4,472 / 9,425 for H. No held transform ties. H alone had 13 near direction ties on the ordinary grid. Independent dense scores and selected witnesses covered 392,100 indexed rows and 784,200 directions. The additional axis checks used 28,800 directional scores per arm per calculation. Disagreement below 4e−15 including density checks, identical flags and pixels. The physical pipeline and guard definitions are shared. Basic physical, legacy, topology, supported equivalence and region checks did not veto the submissions. Both support and similarity did.

Each rejection restored the exact empty checkpoint. There is no valid nonempty predecessor and no protected progress. Retire all streams, geometry, options, combinations and results. No general success rate, reading or width inference. Keep joint site selection. Test whether changing incidence and redistributing the available material can create more clearance than a reach change from the same starting state. Require real support on the changed links, inspect new conflicts with currently clear members and retain the independent full audit.
