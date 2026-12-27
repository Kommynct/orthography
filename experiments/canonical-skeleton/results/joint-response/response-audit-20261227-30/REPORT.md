# E7 · Execution failure before activation

[Protocol](https://github.com/Kommynct/orthography/blob/9d94677aa132631ca6f4923648c508c3dafe89da/experiments/canonical-skeleton/SHARED_WALL.md) · [Source](https://github.com/Kommynct/orthography/commit/9d94677aa132631ca6f4923648c508c3dafe89da) · [Request](https://github.com/Kommynct/orthography/commit/7ae3f7ba001b477f6f5802feb3073e78a566d879) · [Run 52084265950](https://github.com/Kommynct/orthography/actions/runs/52084265950) · [Archive](https://github.com/Kommynct/orthography/commit/889f82a4dab49c428cfa58177562653d553f005e) · [Failure](failure.json) · [Tests](tests.log) · [Provenance](provenance.txt) · [Checksums](SHA256SUMS)

**No experimental result.** Regression stopped the job before any stream draw. There are no challenges, groups, galleries, measurements, witnesses or transactions to interpret. The [E6 decision](../response-audit-20261227-29/REPORT.md) and its [exact empty state](../response-audit-20261227-29/empty.json) stand. Hold four. No change to the scientific roadmap.

## Cause and correction

321 of 322 tests passed in 46.988 s. The failure occurred in the inherited [path allocation test](https://github.com/Kommynct/orthography/blob/9d94677aa132631ca6f4923648c508c3dafe89da/experiments/canonical-skeleton/test_path_allocation.py#L35). It explicitly calls the E6 operation on open paths, a fork and pre-existing cycles, then checks the resulting bridge or new return. The [new verifier](https://github.com/Kommynct/orthography/blob/9d94677aa132631ca6f4923648c508c3dafe89da/experiments/canonical-skeleton/verify_routing.py#L78-L83) demanded E7's shared wall on any cycle, including a deliberate E6 control. The historical operation is valid for its own test. Permitting either operation on a cycle during live decision reconstruction would invalidate the E7 intervention.

All four added unit cases passed. They give no evidence about performance from an empty joint start. Separate the operation-specific check from the check that enforces which operation the live policy uses. Regress both histories on the same opening, including rejection of substitution in each direction. Keep the original regression, geometry, costs, scope and gates. Freeze a prospective amendment and review a fresh source and direct child under a new identifier. Do not repeat this request.

## Verification

One push run, attempt 1, public GitHub-hosted Ubuntu 24.04 x64 image 20261129.29.1, Python 3.13.5. Setup and the three reference font hashes succeeded. All 785 Git pins checked, prior manifests verified, 709 runtime hashes including all 640 experiment Python sources, 28 locked dependencies plus pip 25.1.1. Job 08:54:01–08:56:01 UTC. No experiment time, rendering count or experimental memory record. The direct result-only archive contains three checksummed records and the manifest, 124,746 file bytes. Exit 1 is preserved.
