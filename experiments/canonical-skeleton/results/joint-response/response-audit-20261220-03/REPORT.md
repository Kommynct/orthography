# D3. Arithmetic recovered, physical comparison interrupted

[Run 50624172306](https://github.com/Kommynct/orthography/actions/runs/50624172306) · [Frozen protocol](../../../JOINT_REPAIR_CHECK.md) · [Provenance](provenance.txt) · [Manifest](SHA256SUMS) · [Failure](failure.json) · [Tests](tests.log)

**Failed, exit 21.** The locked public runner passed 184 tests in 24.568 seconds. The first physical support trace then failed after export. No physical decision, accepted checkpoint or admission. Treat the earlier outputs below as partial evidence subject to independent archive verification in [D3b](../../../JOINT_REPAIR_RECOVERY.md). The original error and manifest remain intact.

## Completed checks

[Four precision combinations](numerical.json) on disjoint point controls produced these maximum absolute errors against independent fields. Both precision choices matter on these inputs.

| Field bits | Product bits | Maximum error |
|---|---|---|
| 32 | 32 | 3.690e−7 |
| 32 | 64 | 9.483e−8 |
| 64 | 32 | 4.370e−7 |
| 64 | 64 | 8.882e−16 |

The [saved D1 replay](archive/replay.json) covers 470,520 rows. The largest absolute discrepancy between the two current calculations was 1.55e−15 for both the maximum and the transform chosen by the primary calculation. All six rows that previously exceeded 1e−6 now agree within 2.23e−16. The original flags are unchanged. The two center checks reproduced exactly the six adverse placements 0, 2, 3, 4, 6 and 8. This supports the float64 change on saved masks. D1 stays failed.

Each calculation scored 1,571,590,800 directed transforms, with 6,735 cache hits among 9,552 point requests. The primary calculation took 85.911 s and independent scoring took 85.392 s. [Worst visible matches](archive/witnesses.png).

All 16 exposed transactions were rejected and the original and result hashes matched. [Synthetic controls](logic.json) credited each complete repair restricted to a single family. The clean tie earned no progress. In the two-conflict control only changing both together qualified. Physical evidence of joint repair remains open.

## What the six exported groups establish

[All groups and offsets](GALLERY.md) · [Filled](controls.png) · [Generating axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Frozen proposal](proposal.json)

Both [signed ink](signed.json) and [the link](link.json) changed the first filled path from zero holes to one. Only the link closed its generating path. The nominal raw and minimized views show a loop at 14, 18 and 24 px for both. The other three states and exported paths match across all alternatives. These checks do not establish retention across placements.

| Starting pair, zero-based | Rows above .74 of 151 | Can an edit to 0 change this pair? |
|---|---:|---|
| 0, 1 | 151 | Yes |
| 0, 2 | 0 | Yes |
| 0, 3 | 139 | Yes |
| 1, 2 | 0 | No |
| 1, 3 | 151 | No |
| 2, 3 | 1 | No |

The original 906 comparisons have 442 failures. The proposed change can affect 290 of these. **At least 152 failures must remain** under the fixed observer and untouched states, with a peak of at least 0.864913 rounded to six decimals. The failing edges require touching at least two slots. The only two-slot covers are {0,3} and {1,3}. Either could still fail. Even editing both open paths leaves the 2,3 failure. The one-slot control can measure access and protected progress. Complete repair is already excluded.

## Failure and disposition

[Trace error](error.log). The apex arrived as a two-element NumPy array. At the raw skeleton stage the filter compared that array to the area selector, producing two Boolean values where one was required. Previous tests never passed a coordinate array through all six stages. The first group's 33-position pixels survived. No complete guard record or six-group score table exists in this archive. The original gallery's index link is incomplete. Its first offset sheet has 33 positions, the others have five.

Keep the coordinate fix separate from intervention choice. Resume the identical states, require the original pixels and repeat none of the completed transform sweeps. Preserve every veto and inspect any new adverse rows. Do not tune the exposed group or infer reading performance.
