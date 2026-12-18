# Structural survival stopped at a malformed test fixture

[Run 50241213705](https://github.com/Kommynct/orthography/actions/runs/50241213705) · [Protocol](../../../STRUCTURAL_SURVIVAL.md) · [Original test](https://github.com/Kommynct/orthography/blob/362caaac23e2390a40d9f8fb34a20b1a4ceb15a9/experiments/canonical-skeleton/test_structural_survival.py) · [Tests](tests.log) · [Provenance](provenance.txt) · [Manifest](SHA256SUMS)

Request 4a1814e1 on source 362caaac. First attempt, GitHub-hosted Ubuntu 24 x64 and Python 3.13.5. Source and runtime checks passed. One of 154 regression tests failed. The workflow stopped before reading pixels for the replay or computing the census. No new measurements, no inference about C1 and no generated groups.

The intended H has uprights at columns 8 and 22. The test drew the horizontal row from column 4 through 26 inclusive. This adds two four-step overhangs, so there are six endpoints and two four-way junctions. The observed count of six is correct. The [pruner](../../../skeleton_geometry.py) considers terminal-to-junction path lengths. At cutoff 2 the two upper arms of length 2 should disappear. The horizontal overhangs of length 4 and lower arms of length 5 should survive. The original fixture then has four endpoints and two three-way junctions. An H with a crossbar ending at the uprights instead has four endpoints before pruning and two afterward, with no junctions remaining.

Keep both fixtures, check the four removed pixels exactly on the H, check the overhangs survive, and require no changes below the cutoff. Use a fresh reviewed request on corrected tests. Preserve the original observer, all archived evidence, all comparison and protection rules, the full verification budget and the same stopping criteria.
