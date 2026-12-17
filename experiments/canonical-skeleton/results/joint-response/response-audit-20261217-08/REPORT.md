# A. Exact subdivision changed eligibility and produced apparent repairs

[Protocol](../../../SUBDIVISION_AUDIT.md) · [Source](https://github.com/Kommynct/orthography/commit/89f828add495396a2b16dc8ba3c819cc4ad36375) · [Request](https://github.com/Kommynct/orthography/commit/dba5d6acae6c37419eb2c2c5603e8e05d791bc3f) · [Run](https://github.com/Kommynct/orthography/actions/runs/50124577421) · [Archive](https://github.com/Kommynct/orthography/commit/1ae3aceafe8f1bf92e81a793ee35afe1e927a2b0) · [115 tests](tests.log) · [Provenance](provenance.txt) · [Results](summary.json) · [All views and witnesses](GALLERY.md)

**The primary transition occurred.** A 10-unit straight sweep passed every local test. One exact subdivision made it fail the 1.5 edge minimum while retaining its 10-unit path. A separate split of a variable-radius arch appeared to repair 18 visible comparisons without changing the underlying stroke. Keep every gate binding. Do not reward those repairs or change the optimizer.

![Eight measured groups including rejections](controls.png)

## What changed

Each row below compares the entire arm with the four originals. A local pass requires the physical and legacy checks, generating axis and topology agreement in all 54 views per column. Group failures count six generating-axis and 2,916 visible comparisons. Score changes count absolute differences above 1e−6. New and repaired flags use strict >.74 with no slack.

| Arm | Locally eligible / 4 | Changed axis rows | Changed visible rows | New | Repaired | Failures / 2,922 | Peak |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 4 | 0 | 0 | 0 | 0 | 933 | .835932 |
| Half | 4 | 6 | 81 | 0 | 18 | 915 | .835932 |
| Early | 0 | 6 | 108 | 0 | 18 | 915 | .835932 |
| Interior | 4 | 6 | 214 | 0 | 18 | 915 | .835932 |
| Nested | 0 | 6 | 81 | 0 | 18 | 915 | .835932 |
| Reverse | 4 | 0 | 0 | 0 | 0 | 933 | .835932 |
| Speed | 3 | 0 | 0 | 0 | 0 | 933 | .835932 |
| Physical | 3 | 5 | 2,916 | 528 | 0 | 1,461 | 1.000000 |

**No group passed.** All 32 controls retained agreement between vector and extracted component and hole counts. The group peak in the first seven arms was the 14 px raw arch against the straight stroke at (0,+.05) on both sides. The four splits on this panel are related perturbations. Their outcomes cannot be counted as independent replications. [Full table](nine.npz) · [Indices and transforms](index.json) · [Independent scores](verified.npz).

## Three distinct mechanisms

1. **Eligibility.** The [early straight](early-0-observations.json) has edges .625 and 9.375. Its exact polygon support difference from the original was zero under the overlay model. All nine raster arrays, 54 masks and 1,458 incident visible comparisons were unchanged against fixed rivals. The only veto was shortest cubic. Nested splitting reproduced this. Both early and nested split all four columns into locally rejected representations, with no other veto. Only the straight case met the full isolation test in each of those arms. Separately, monotone reparameterization reduced relative speed from 1 to .030229, below .12. It triggered both parameter regularity flags on an unchanged line with no comparison change. A poorly conditioned coordinate system can describe a regular physical path.
2. **Axis sampling.** [axis_points](../../../joint_axis_restoration.py) sets the sample count per edge, includes both endpoints and concatenates the arrays. The early straight has 31 samples instead of 30, including two copies at the join. All three axis scores against fixed rivals changed, by up to .008689. The half split uses 32 samples and changes those scores by up to .024217. No associated axis flag flipped. The largest isolated axis score shift among the subdivisions was .061581 for the nested loop. Physical integration and this point cloud measure different quantities.
3. **Export and observation.** The [half arch](half-1-observations.json) preserved the radius and centerline to 2.23e−16 control error and path length 15.86563621. Polygon symmetric difference was .02644749 square units. [sweep](../../../vector_topology_constructor.py) chooses the polygon resolution of its disks from each input edge's maximum radius, then adaptively bisects each edge independently. Halving changes the first child's radius maximum. The individual contributions of disk resolution, partition and overlay have not been isolated. Across nine offsets, 665 raster entries, seven raw pixels and 83 minimized pixels changed. At (+.05,0), 24 px, maximum filtered difference .0003223 became a normalized difference of roughly 1/255. Two threshold pixels, five raw pixels and 83 minimized pixels changed. Compare the second row of [original](original-audit-minimized.png) and [half](half-audit-minimized.png). Its crown becomes flatter. Against the original rivals the arch alone accounts for 10 initial and eight additional apparent repairs, no new failures. The largest visible change was .062874 against the branch at 24 minimized. Unchanged topology and a small area error do not secure the score.

The bounds on true support error are numerical. For example the straight export covers 28.500961 square units while its independent ideal envelope spans 28.522077–28.532033. The two straight exports are equal to each other despite this approximation. Across the equivalent controls, Hermite reconstruction agreed within 3.56e−15. Independent quadrature agreed with coherent lengths within the frozen 1e−8. No general curved affine certificate follows.

## Actual edits and visual review

[Axes](generated-axes.png) · [Raw](raw-controls.png) · [Minimized](minimized-controls.png) · [Transform overlays](witnesses.png) · [Physical offsets](physical-audit-raw.png). The last row thins the line, flattens the arch, shortens the branch and opens the loop. Against fixed rivals, thinning alone repaired 32 rows and broke nine. The [one-unit branch](physical-2-observations.json) correctly failed both coherent and edge length. Its degree-three generating junction remains, but every raw and minimized view has two terminal pixels and zero junction pixels. The shortened stroke nearly coincides with the transformed straight stroke (.99999994). The [cut](physical-3-observations.json) opened the counter in every extracted view while the generating cycle remained closed. Preserve signed support and generated axes separately.

## Verification and next decision

Public GitHub-hosted Linux x64, attempt 1, CPython 3.13.5, verified lock. Exact state, path, axis and five-offset raster restarts. All 57,984 overlapping scores agreed exactly. Independent float64 maximization in both directions and recorded-winner reconstruction across all 187,008 scores agreed within 8.46e−7 with identical flags. The scorer verification shares the exported geometry and masks, so it cannot detect a shared upstream error. The runner measured 448 observation renders, 1,344 raw and 1,344 minimized masks. Initial and full scoring used 11,838,000 and 34,882,800 directed evaluations with 731/992 and 1,321/1,760 point cache hits. Independent replay used another 34,882,800 evaluations in 10.75 s. Total through summary 108.05 s, peak 507,624 KiB. [Hashes](SHA256SUMS).

**Stage 1 stays open.** A scalar change from shortest edge to coherent length would leave the axis and raster artifacts intact and could conceal genuine physical defects. Test a narrower correction before further opportunity work. Retain the physical program unchanged for a verified coordinate-only split. Require a replayable record, independent polynomial and radius check, exact child identity and unchanged attachments, signed patches and precision. Any changed child requires full physical evaluation. Check true short branches, signed changes, small real edits, invalid records and originally vetoed states. Avoid guessing equivalence from closeness or degree two. Keep direct child diagnostics, including every veto. The [eight-context proof](../response-audit-20261217-07/REPORT.md) still applies to its original domains. Nothing here demonstrates a new protected opportunity, autonomous discovery or reading performance.
