# R1a. Both proposals protect every pass and leave 32 failures

[Frozen method](https://github.com/Kommynct/orthography/blob/751ec55bbbfc0c5d6cb98c5b3591f62f2a82aa9f/experiments/canonical-skeleton/BLIND_RECOVERY.md) · [Amendment](https://github.com/Kommynct/orthography/blob/751ec55bbbfc0c5d6cb98c5b3591f62f2a82aa9f/experiments/canonical-skeleton/opportunity_spec.json) · [Source](https://github.com/Kommynct/orthography/commit/751ec55bbbfc0c5d6cb98c5b3591f62f2a82aa9f) · [Request](https://github.com/Kommynct/orthography/commit/34214fc149be514c3d84fa2d07b9e90d93b5bace) · [Run 52055179342](https://github.com/Kommynct/orthography/actions/runs/52055179342) · [Archive](https://github.com/Kommynct/orthography/commit/a817d9c32d62fbc9d20f2aa8438b8de05e671447) · [Manifest](SHA256SUMS)

**Protected progress only.** The independently checked answer proves this problem has a repair. Neither worker recovered one. They submitted the same geometry, cleared 13,046 failures and introduced none. Both isolated transactions restored the exact starting bytes. A single shared problem and two identical outcomes give no estimate of success frequency or policy advantage.

![Starting failure above verified reference](reference/controls.png)

![Base above rejected worst-pair and all-rival submissions](trials/controls.png)

[Full gallery](GALLERY.md) · [Reference axes, extractions, placements and overlays](reference/GALLERY.md) · [Trial axes, extractions, placements and overlays](trials/GALLERY.md) · [Reference decisions](reference/control.json) · [Trial decisions](trials/control.json) · [Verification](verification.json)

## What survived the change

The starting interval failed all 6,535 comparisons with each of slots 1 and 3 and eight 24 px minimized comparisons with slot 2. This left 6,527 incident passes and 19,605 fixed rows. Fixed drift was zero. Each row tests both directions over 1,200 transforms. All five measured groups passed the physical, legacy, continuous, exact and support checks in this domain. Both signs made real changes at the start. Exported area went from 25.30286 to 65.65999 for the reference and 66.60975 for either proposal. Both envelopes, finer geometry, exports and all 198 matched extractions support the opening, including retained poles and radii, new extrema and vacated midpoint.

| Group | Axis failures | First 5 visible | First 9 visible | Remaining visible | Full peak | Transaction |
|---|---:|---:|---:|---:|---:|---|
| Start and fresh base | 2 | 300 | 972 | 12,104 | .900819175 | Preserve |
| Reference | 0 | 0 | 0 | 0 | .734208 | [Replace in isolation](reference/state.json) |
| Worst pair | 0 | 0 | 0 | 32 | .742855580 | [Rollback](trials/state-worst.json) |
| All rivals | 0 | 0 | 0 | 32 | .742855580 | [Rollback](trials/state-all.json) |

The five-offset subset nests inside nine. Every family excess fell on both calculations. Overall excess fell .1579635951 for each worker. The two staged hashes agree (fad5c45f…d2888). The two result hashes equal the original (fa49fbd3…6d54d). Inspection of the actual vector groups, axes, raw and minimized triplets, 33 placements of each distinct state, all pair overlays and recovered rows found the prescribed openings and intact fixed attachments. Raw tips vary by phase. No extra visual exclusion. Starting and duplicate trial pixel archives match byte for byte within each pair of repeated states.

The [old worst row](trials/repaired-all.png) 13361 fell to .729422. The visible nine-offset peak was .7391942552 and even the first 17 missed every failure. Sixteen raw and sixteen minimized 14 px comparisons with slot 3 still fail. In [row 13761](trials/pair-0-3.png) transform 210 compresses slot 0 at 20 across the outer edges of slot 3 at 30. Compare the [reference](reference/pair-0-3.png) at 15 and 0 under 960. All 19,605 incident winners changed from base to each trial, including 19,430 directions. [Trials](trials/turnover.json) have 22,583 exact and 34,280 within-1e−12 directional ties, nine near-equal direction gaps. Reference comparison has 19,141 and 25,582 ties, six such gaps, 19,605 changes and 19,601 direction changes.

## What this result cannot diagnose

The [all-rival](all-answer.json) and [worst-pair](worst-answer.json) workers each used 65 probes, 50,400 directed scores per probe. The symmetric initial finite response had rank 4 of 8 at 1e−12. Both selected probe 42 at .7405570363, already above the veto. The [separate all-placement forecast](prediction.json) peaked at .7493194992. Each had 760 false alarms, zero misses, 19,389 rows with differing directional choices and 4,458 tied predictions in 19,605 affected rows. Maximum absolute error .0385854, axis error below 1e−15. This forecast substitutes the generating axis for all new extractions. Neither screen certifies feasibility. No physical comparison among the unsubmitted probes can be inferred.

The chart fixes angular spans with strictly positive turning. It cannot exactly represent the straight intervals in the verified answer. Another eligible answer could still be in reach. The fixed witness approximation, limited poll and chart could each matter. Compare coordinated changes of tangent turn and length against the existing all-rival search on fresh data. Preserve closure, score all rivals, distinguish internal trials from physical decisions and separate search access from selection with construction-only information. Develop changes reusable on other paths and jointly editable members. Retire every realization and response. No empty construction, reader inference or qualification.

## Integrity and cost

The [job](https://github.com/Kommynct/orthography/actions/runs/52055179342/job/160955211322) ran on public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, attempt 1, CPython 3.13.5, hash-locked CPU packages and checked fonts. [Provenance](provenance.txt) agrees with the request, parent and tree. [259 tests](tests.log) passed in 75.008 s. The logged [commitment](commitment.json) at 04:18:17 UTC precedes both sealed response hashes at 04:18:33. [Projected inputs](inputs.json), blocked file, directory, process and socket probes, [worst replay](worst-replay.json) and [all replay](all-replay.json) agree with the verified payload and deterministic responses. Primary worker times 3.884 and 3.911 s, replays 3.991 and 4.047 s.

The [reference restart](reference/restart.json) and [trial restart](trials/restart.json) confirm 196,050 indexed rows, 392,100 directional maxima and as many selected scores, errors at most 2.11e−15 and identical strict flags. Rendering, extraction, physical checks and dependencies are shared. Input projection excludes the withheld rows. However, reference and start shared a numerical batch. [Rebatching the same start with the proposals](starting-parity.json) changed scores by at most 7.78e−16 with identical flags but 123 choice and 197 tie-count entries changed. This does not establish leakage or exact input independence from hidden batching. Compute the public evidence separately before further discovery claims.

[Experiment](elapsed-seconds.txt) 465 s. Reference primary/restart 91.792/90.239 s and trials 98.833/112.382 s, respective independent scoring 31.912 and 23.509 s. Peak reported 560,640 KiB. 1,320 placement observations, 168 exact primary reuses, 1,152 renders and 3,456 raw and as many minimized extractions. Each scorer used 1,592 and 2,388 point requests with 677 and 1,477 hits, evaluating 165,778,800 and 164,324,400 directed scores. [Forecast](prediction-cost.json) 25.239 s, 19,034 hits in 19,605 requests, 2,740,800 directed scores. The archive includes both dense tables, witnesses and failures.
