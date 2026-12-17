# No protected decrease in eight complete measured domains

[Protocol](../../../JOINT_BOUND.md) · [Source](https://github.com/Kommynct/orthography/commit/2f5ccb7048834b413583afa2eba0ed130b14fc47) · [Request](https://github.com/Kommynct/orthography/commit/02cc7bc7894d0fe680b0526ee72f77c48c1cd9d7) · [Run](https://github.com/Kommynct/orthography/actions/runs/50067436139) · [Archive](https://github.com/Kommynct/orthography/commit/f1633ce9df58dca0c6f644fb35c297eef2f2c092) · [13 tests](tests.log) · [Results](summary.json) · [Provenance](provenance.txt)

**Decision.** A better selector cannot produce a protected decrease in any of these eight measured contexts. Even with all eight identities allowed to change together, every strict decrease breaks at least one passing comparison. Across the cases the minimum ranges from 5 to 307. This rules out blaming the outcome solely on one-at-a-time editing or beam pruning. It leaves the geometry offered to the selector, its resolution, the observation pipeline and their interactions open.

## Exact bounds

Starts are the [provisional groups used for terminal edits](../response-audit-20261217-06/REPORT.md) in the two distinct eight-control archives. The first row is the separate four-control positive check, Phase233 round 3 parent 11. Each remaining row covers every combination of locally valid options in that round, including the start and repeats. Together the eight domains contain 3,693,340,272 indexed assignments. They share shapes and starts and do not represent that many independent observations.

A strict decrease lowers the maximum by more than 1e−6 over all 4,228 comparisons at eight, or 906 at four. Damage counts previously passing rows that exceed .74 at the destination. The reported minimum is exact over all strict decreases. Width is the fewest changed option indices attaining that minimum. The final peak column describes one attaining assignment. It is not an optimum over peak. Every positive-damage example remains rejected. Links contain the compressed proof, option map and verification indices.

| Archive and round | Locally valid product | Initial failures | Initial peak | Minimum damage | Width | Example peak | Proof leaves |
|---|---:|---:|---:|---:|---:|---:|---:|
| [233-3](233-3.json.gz) | 19,440 | 199 | 0.799538 | 0 | 1 | 0.767824 | 12 |
| [234-1](234-1.json.gz) | 38,918,880 | 1366 | 0.997635 | 90 | 1 | 0.997322 | 1,619 |
| [234-2](234-2.json.gz) | 574,938,000 | 772 | 0.999671 | 27 | 1 | 0.998401 | 2,062 |
| [234-3](234-3.json.gz) | 179,625,600 | 745 | 0.994317 | 15 | 1 | 0.993019 | 544 |
| [234-4](234-4.json.gz) | 454,053,600 | 510 | 0.997393 | 9 | 1 | 0.997124 | 2,362 |
| [243-1](243-1.json.gz) | 332,186,400 | 591 | 0.996905 | 82 | 4 | 0.995477 | 2,573 |
| [243-2](243-2.json.gz) | 1,102,015,200 | 681 | 0.997191 | 5 | 1 | 0.996905 | 894 |
| [243-3](243-3.json.gz) | 604,636,032 | 541 | 0.996905 | 181 | 1 | 0.985315 | 5,810 |
| [243-4](243-4.json.gz) | 406,966,560 | 515 | 0.919082 | 307 | 4 | 0.887844 | 108,396 |

The [four-control replay](../response-audit-20261217-04/REPORT.md) reproduced a one-block step fixing 184 failures and leaving 15 without damage. At eight, the last 243 case admits a decrease from .919082 to .887844 at the damage minimum. That example repairs 208 failures and creates 307. It would leave 614 instead of 515. Score decrease by itself is unsafe as a transaction test.

## Which constraints obstruct progress?

All eight cases have a lower peak when protected rows are ignored. With the complete peak test still binding, protecting only visible rows already excludes every lower peak in all eight. Protecting only generating axes allows a decrease in seven cases. In 243 round 4, even each family alone blocks a decrease. Neither family can be dropped. These comparisons diagnose the obstruction without changing acceptance.

Each case has an inclusion-minimal collection of three to eight pair protection requirements sufficient to forbid all decreases under the global peak requirement. The exact sets are in [core](summary.json). For 243 round 2, protecting just pairs (0,5), (5,7), (6,7) suffices. Removing any one **from that restricted set** allows a decrease. For 243 round 4, the corresponding set is (2,5), (2,7), (3,7), (5,7). These sets depend on deletion order. Other protections outside the set may also block progress. No implication that an individual pair or glyph is intrinsically responsible.

**Verification.** Bound search charged one integer per new violation with exact changed-block tie breaking. A second implementation rebuilt the charges from the original scores and verified the lower bound on each disjoint prefix, total coverage and the attaining upper bound. The check repeated after serializing every proof. Independent propagation over pair compatibilities agreed on protected existence in all nine cases. No caps. The largest search used 118,564 cost nodes of 150,000. All cases including input and serialized verification took 17.04 s at 291,324 KiB peak. No fresh renderings, extractions, transforms, affine audits or geometry. [Original panels](../response-audit-20261217-06/REPORT.md#original-attempted-shapes).

**Limits and next decision.** Even an indirect sequence within a fixed table cannot end at a lower peak while retaining all original passes. The proof says nothing about endpoints outside the option sets, intermediate geometry opening new directions, continuous capacity, unmeasured offsets, or human reading. Test whether the allowed representation can introduce genuinely new, jointly compatible structural changes while retaining existing checks. Use fresh measurement controls and an independently established attainable change. Hold shape-preserving reparameterization, rigid placement, genuine broad deformation and signed topology changes apart. Separate a missing edit from an edit erased by export or observation. No reuse of these rejected inputs for initialization.
