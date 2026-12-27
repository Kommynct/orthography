# E8 · Translation test failed before any draw

[Protocol](https://github.com/Kommynct/orthography/blob/9e2f341d720713fa945af18b193f7f04dbf9430f/experiments/canonical-skeleton/APERTURE_FLOW.md) · [Source](https://github.com/Kommynct/orthography/commit/9e2f341d720713fa945af18b193f7f04dbf9430f) · [Request](https://github.com/Kommynct/orthography/commit/f20ced3701ed29f3e82468603757d00de6bf3661) · [Run 52087849180](https://github.com/Kommynct/orthography/actions/runs/52087849180) · [Archive](https://github.com/Kommynct/orthography/commit/37f80b87c5fe7aa6fb5078b033f41312cd29a560) · [Failure](failure.json) · [Tests](tests.log) · [Provenance](provenance.txt) · [Checksums](SHA256SUMS)

**No scientific result.** Regression prevented the experiment and downstream mask diagnosis from running. No fresh starts, challenges, search histories, galleries, scores, witnesses, memory measurements or transactions exist for this request. Keep the [E7a decision](../response-audit-20261227-31/REPORT.md) and exact [empty state](../response-audit-20261227-31/empty.json). The scientific roadmap is unchanged.

## Failure and correction

327 of 328 regressions passed in 57.562 s. The [directional derivative test](https://github.com/Kommynct/orthography/blob/9e2f341d720713fa945af18b193f7f04dbf9430f/experiments/canonical-skeleton/test_aperture_flow.py#L26-L40) failed at the separate translation check. The gradient sum was about (−.000589, .000159) against zero at absolute tolerance 1e−11. The directional checks preceding this assertion did not fail. The other four new tests, including independent purchase reconstruction with vetoed tags and both diagonal orientations, passed.

The [construction cost](https://github.com/Kommynct/orthography/blob/9e2f341d720713fa945af18b193f7f04dbf9430f/experiments/canonical-skeleton/aperture_flow.py) penalizes squared coordinate movement from a fixed starting mesh. A common translation changes that term despite leaving all relative distances, arc lengths and centered masses unchanged. Its gradient contributes .019 times the sum of the displacements, which need not vanish for a scaled mesh with nonzero mean. Neither the measured gradient nor the finite difference alone establishes translation invariance. This test covers the internal shape fit only. The actual exported placement checks stay binding.

Remove the common displacement from the penalty and its derivative. Keep the numerical search in that centered subspace, retain the original tolerance and compare energy, gradient and estimated occupancies under independent translations and nonrigid changes. Regress before any draw. Use a new frozen amendment, reviewed source and fresh direct request. Never rerun this marker.

## Verification

One push job, attempt 1 on public GitHub-hosted Ubuntu 24.04 x64 image 20261129.29.1, Python 3.13.5. Job 09:25:36–09:27:51 UTC. Preflight, prior manifests, all 795 Git pins, all three font hashes, 28 locked packages plus pip 25.1.1 and 715 runtime digests including 644 experiment Python sources checked. The direct result-only archive contains three checksummed files and the manifest, 126,610 bytes. Exit 1 preserved.
