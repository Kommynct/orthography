# E1 · One empty state, five rejected submissions

[Protocol](https://github.com/Kommynct/orthography/blob/0efc5b7fe508a6f0ddd128f2479fa0025c0692d0/experiments/canonical-skeleton/COLLECTIVE_FOUR.md) · [Source](https://github.com/Kommynct/orthography/commit/0efc5b7fe508a6f0ddd128f2479fa0025c0692d0) · [Request](https://github.com/Kommynct/orthography/commit/138870c0d17bb99965b876acb51c552af1c36ed3) · [Run 52067892073](https://github.com/Kommynct/orthography/actions/runs/52067892073) · [Archive](https://github.com/Kommynct/orthography/commit/07bec03ae16822ed874ae887c445f6fcc1ab5ffe) · [Manifest](SHA256SUMS) · [Tests](tests.log) · [Runtime and inputs](provenance.txt)

**Stay at four.** The collective step produced distinct geometry. Keeping only the best quartet after each round lost alternatives before they could be tested against later edits. In the second round of each distinct start, every edge could pass somewhere among locally clean choices. No quartet passed all six edges together. Later rounds also lacked physically supported alternatives. Whether retaining them would have sufficed was never measured.

[Empty bytes](empty.json) · [Starts](starts.json) · [Sealed submissions](sealed.json) · [Held transforms](transfer.json) · [Row index](index.json) · [Search and measurement](summary.json) · [Turnover](changes.npz) · [Independent verification](verification.json) · [Decisions](transactions.json)

## Actual submissions

Each grid has 39,210 rows per submission. Counts above .74 use unrounded scores. Support losses count failed size, displacement and extraction combinations over all identities. Density columns are the two extra generating-axis peaks.

| Start and review | Axis peak | Ordinary peak / failures | Held peak / failures | Density | Support losses |
|---|---:|---:|---:|---:|---:|
| [A](A/GALLERY.md) · [development](A/search/GALLERY.md) | .732584 | .862462 / 4,756 | .860011 / 3,758 | .717167 / .724013 | 52 |
| [B](B/GALLERY.md) · [development](B/search/GALLERY.md) | .769650 | .821275 / 6,536 | .819030 / 3,607 | .761812 / .767466 | 4 |
| [C](C/GALLERY.md) · [development](C/search/GALLERY.md) | .933036 | .975466 / 6,535 | .982750 / 6,535 | .928512 / .929222 | 10 |
| [P](P/GALLERY.md) · [development](P/search/GALLERY.md) | .732584 | .862462 / 4,756 | .860011 / 3,758 | .717167 / .724013 | 52 |
| [H](H/GALLERY.md) · [development](H/search/GALLERY.md) | .976971 | .999247 / 39,210 | .997739 / 39,210 | .976953 / .977242 | 193 |

![A](A/controls.png)
![B](B/controls.png)
![C](C/controls.png)
![P](P/controls.png)
![H](H/controls.png)

I reviewed the development groups and choices, exports, generating paths, raw and minimized skeletons, full displacement panels and both sets of pair overlays. All five have visual reasons for rejection. The [phase panels](A/A-audit-minimized.png) explain why a passing generating axis alone would admit a fragile result.

* [A](A/A-guards.json) has zero generating failures. Its first five positions give 138 visible failures, nine give 375 and the remainder add 4,381. The worst is [14 px minimized](A/witnesses.png), slots 2 and 0 at 31 and 22, transform 144. The loop contracts to a small triangle or loses a projection. Its compressed view overlaps the fork. All support losses occur on 2 after minimization, including a nominal quarter probe. The shallow bend of 1 often straightens. P repeats these losses on the corresponding members. Despite the smaller held total, 705 ordinary passes fail on held transforms.
* [B](B/B-guards.json) concentrates 6,522 failures on 1–2 and 14 on 0–2. The loop with a stem under compression competes with an open stroke. Minimization on 2 loses the intended excursion twice each at 14 and 24 px. Signed depths become negative despite matched endpoints.
* [C](C/C-guards.json) puts every failure on 1–3. The two forks [almost coincide](C/pair-1-3.png) under transformation. Five positions at 14 px also lose junction support on 1 in both extractions. One requested operation was unavailable and the logged fallback ran. Comparing A to C and C to B shows sensitivity to initialization and basis respectively. These are conditional comparisons.
* [H](H/H-guards.json) preserves similar narrow waves. Their reduced views become near lines. The [response](H/search/response.json) has rank 16 and no flat column, yet nonadditivity reaches .054858 and maximum absolute prediction error .126273. It loses support across all four members. Every A score is lower than H on each panel. Ordinary winning witnesses change on 39,151 rows and direction on 15,286. This matched comparison concerns two entire procedures from one activation. It cannot isolate any one design choice or establish general superiority.

## Locate the obstruction

The second round screened joint minima are .782043, .768770 and .978286 for [A](A/search/response.json), [B](B/search/response.json) and [C](C/search/response.json). Across all 84 choices per start, no locally intact choice cleared the measured rows. A's only score-clear choice in round five (.733067, tags 12, 13, 22, 15) lost incidence on tag 22 in both views at 14 and 18 px. Bypassing it was justified. A made no further change after round three. A's final development peak .808011 also understates the complete peak. P reproduces A's selected sequence, pixels, directional scores, winners, flags and disposition exactly after undoing the permutation. There is no evidence for advancing by reranking the same tested choices.

The next test should allow changes proposed at different times to compete together. Use all available pair measurements to bound the best complete quartet, distinguish a missing edge from incompatibility, test how many choices a single retained predecessor loses on those same measurements, and trace persistence before choosing. Include broad continuous changes of heading along the open paths. Do not encode an inventory of roles, recycle a measured shape or give the solver any held results.

## Execution and custody

One attempt on public GitHub-hosted x64 Ubuntu 24.04 image 20261129.29.1, Python 3.13.5 with locked libraries and pinned fonts. Source, direct request and result-only archive agree. Verified 734 input pins, runtime provenance including 621 Python inputs, 292 passing tests in 46.754 s and 370 experiment seconds. The archive before this interpretation has 253 files and 41,338,156 bytes including the 252-entry manifest. The starts, 44-file seal and later independent draw match the run commitments in order. Each isolated invocation passed four denial checks. Fresh replay matched response bytes and all search pixels.

Each poll used 35 development renders and 1,087 comparisons, H 36 and 1,050, each in both directions × 1,200. First invocations took 13.46–14.32 s rounded. Peak cumulative child high-water mark 2,843,620 KiB. Including replay and restart there were 352 development and 1,320 submission renders with 5,016 masks per extraction. The primary and restart records retain costs, exact ties and selected transforms. Per calculation, ordinary / held field transformations were 111,670,800 / 17,867,328 on A and P, 110,485,200 / 17,677,632 on B, 118,304,400 / 18,928,704 on C and 98,552,400 / 15,768,384 on H. Each grid used 796 input requests per arm with 45, 49, 23, 45 and 91 cache hits in A, B, C, P, H order. Primary / restart seconds in that order were 52.40 / 48.86, 48.97 / 45.28, 49.53 / 45.33, 52.26 / 48.96 and 41.21 / 37.47. H has nine ordinary near direction ties. The other ordinary counts and all held counts are zero. Axis sampling separately added 28,800 directional scores per arm and calculation.

Verified 392,100 indexed rows, 784,200 directional maxima and as many selected scores with disagreement below 2.56e−15 and identical flags. The independent scorer uses the same physical pipeline and definitions. Local physical, legacy, topology, axis and affine checks did not exclude these submissions. Persistence and similarity did. Each result restored the [empty checkpoint](empty.json) byte for byte. No predecessor with defined comparisons exists at initialization. No protected progress, feasible group, population inference, learned reading or width result. Retire every stream, edit and submission from construction and independent evaluation.
