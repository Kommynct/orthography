# E13 · Stopped at a fixture error before any draw

[Protocol](https://github.com/Kommynct/orthography/blob/0359e5c87ec8fe43e122109ca39102b06dacd71b/experiments/canonical-skeleton/TERMINAL_RESERVE.md) · [Source](https://github.com/Kommynct/orthography/commit/0359e5c87ec8fe43e122109ca39102b06dacd71b) · [Request](https://github.com/Kommynct/orthography/commit/d6460a862ff5b7893052a3e5c3389ca93d1e21fb) · [Run 52102846883](https://github.com/Kommynct/orthography/actions/runs/52102846883) · [Archive](https://github.com/Kommynct/orthography/commit/2a4739fb29f35c073bcd6dd3334a945485652264)

[Failure](failure.json) · [Regression log](tests.log) · [Inputs](provenance.txt) · [Checksums](SHA256SUMS)

**Execution failure. No scientific result.** One public GitHub-hosted Ubuntu 24.04 x64 attempt on image 20261129.29.1, Python 3.13.5. Verified the single request-only child and its archive-only child, four files, 132,128 bytes, three checksums. Checked 833 pins including 661 experiment Python files, 739 runtime digests, the 28 locked packages and three historical font hashes. Of 353 tests in 65.901 s, 352 passed. The run took 158 s. No experiment started. No start, seal, held draw, candidate, score, witness, image, restart, admission or rollback occurred.

## First error

The [new test](https://github.com/Kommynct/orthography/blob/0359e5c87ec8fe43e122109ca39102b06dacd71b/experiments/canonical-skeleton/test_terminal_reserve.py#L69-L74) intended two junctions joined by a path. The tip at (10, 6) received node 3 before (14, 10) received node 4. The last two calls asked to attach at (14, 10) using 3. [Insertion](https://github.com/Kommynct/orthography/blob/0359e5c87ec8fe43e122109ca39102b06dacd71b/experiments/canonical-skeleton/free_geometry_state.py#L43-L60) correctly rejected the first mismatch. The test never exercised its signed geometry. The other new regressions passed, including the real pruning threshold and the independent reconstruction on a permuted symbolic ledger.

## Correction required

Build the fixture with the junction indices returned by insertion, check the actual attachment coordinates and degrees, and add a regression requiring the original mismatch to be rejected without mutation. Retain every movement, verification and acceptance rule. Only a separately reviewed source and new request after correction may run. No replay or revision of the [last scientific decision](../response-audit-20261227-38/REPORT.md).
