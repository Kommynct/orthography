# C1. A clean bend transfers the conflict to a different rival

[Run 50211892868](https://github.com/Kommynct/orthography/actions/runs/50211892868) · [Protocol](../../../CONTROLLED_OPPORTUNITIES.md) · [Design](design.json) · [Gallery with all fourteen groups](GALLERY.md) · [Full contrasts and row IDs](contrasts.json) · [Summary](summary.json) · [Checksums](SHA256SUMS)

**Both primary hypotheses failed.** All fourteen groups passed the recorded non-score guards. None clears the .74 ceiling. The strongest competing explanation is a structural change in the *unchanged rival* during minimization. Keep every failure. No discovery, solver, template or alphabet follows from these controls.

![All fixed test cases](controls.png)

## Where the apparent success breaks

The four primary contrasts all clear the initial five-offset screen. In the unshifted comparison the worst score falls from .817974 to .728090, with all 136 failures removed across 906 rows. The nine-offset audit reverses the decision. Each condition uses 2,922 rows over six distinct pairs. Counts of rows do not count independent glyphs or human errors.

| Straight reference → bend | Old failures repaired | New failures | Worst before | Worst after | Target present | Raw / minimized incidence correct in both |
|---|---:|---:|---:|---:|---:|---:|
| Chord | 437 | 36 | .817974 | .962282 | 27/27 | 27/27, 27/27 |
| Equal arclength | 433 | 36 | .817974 | .962282 | 27/27 | 27/27, 27/27 |
| Shifted chord | 436 | 36 | .818010 | .968078 | 27/27 | 27/27, 26/27 |
| Shifted equal arclength | 435 | 36 | .818172 | .968078 | 27/27 | 27/27, 26/27 |

The measured bend and long line both span 12.958859 units of arclength. The chord measures 10.2. Matching length does not match spatial mass distribution. Translating slot zero alone by (+.31, −.22) leaves the same new row IDs. The [shifted bend](shift-shiftBow-trace.json) also acquires an extra terminal and junction pixel at 14 px, offset (−.05, 0), during minimization. The midpoint probe alone misses that loss.

The [index](index.json) places all 36 new flags at pair (0,3), 14/minimized, all nine placements of the bend against the four diagonal placements of slot 3, indices 5–8. The original rival at the peak was slot 1. Compare the last column of [the raw views](bow-audit-raw.png) and [the minimized views](bow-audit-minimized.png). Each triplet starts at 14 px. The raw H retains its crossbar and arms. In those four minimized views it becomes one arch, facing up or down. At the worst unshifted comparison the transformed H at offset 5 nearly covers the bend at offset 4. Raw 14 px scores in the entire group remain at or below .724320. All 18 and 24 px rows and every generating-axis row pass in the bend group.

![Worst visible matches including rejected cases](witnesses.png)

The [guard](bow-guards.json) accepts matching component and hole counts. An H and an arch each have one component and no holes. [Local eligibility](../../../structural_identity_foundation.py) does not require preservation of either of the two junctions. [C1](../../../controlled_opportunities.py) traced only the intervention slot in this contrast. Full comparison caught what that trace missed. Inspect *both* endpoints of each new conflict. The [minimizer](../../../skeleton_geometry.py) prunes short terminal runs before fitting. Component and hole counts can survive that operation, and the later core fidelity check starts from the already pruned support. The gallery identifies the interval of loss. Separating pruning, fitting and their interaction requires a matched replay. A measured collision alone cannot decide whether the renderer lost useful evidence, whether simplification did, or whether humans confuse the two glyphs.

## Other controls

- The microscopic step and midpoint split changed no flags and left the peak unchanged. Length alone repaired four rows with zero peak gain. Translating the long line broke two passes.
- Extending the junction lowered the peak to .778340, repaired 109 and broke 60. Three of nine 14 px minimized views lost the tip criterion. Opening the ring retained its topology contrast 27/27 but introduced 36 failures.
- In the signed panel the two disjoint equal-axis pairs reached one to numerical precision. Neither unilateral move lowered the all-row peak by more than 1e−6. The combined move repaired 486 rows, introduced 36, and retained two axis failures. Its all-row peak fell from about 1 to .962282 while the visible peak rose from .851408. The right-side landmark first failed at filtering in 24 of 27 observations. Left → both improves only the all-row peak. No visible gain follows. A mathematical obstruction to a single move does not guarantee a useful joint move.

## Integrity and next decision

[Provenance](provenance.txt) records request 17dbf247, source 6c2791ec and first attempt on public hosted Linux x64. [148 tests](tests.log) passed. Archive 99d94627 follows the request. 784 observation renders and 2,352 masks of each kind. All 177,576 shared entries matched exactly. Across 572,712 nine-offset entries the independent float64 remaximum and saved-winner errors were below 8.21e−7 with identical flags. Both checks share masks. 27,777,600 and 82,562,400 directed evaluations with 1,352/1,736 and 2,426/3,080 point hits. Verification used 82,562,400 in 27.13 s. Through summary 215.45 s, peak RSS 586,008 KiB.

[Architecture review](../../../ARCHITECTURE_REVIEW.md#four-shapes-and-36-slots-18-december-2026) separates the supplied controls from genuine repair and from the full-size projection. Preserve the original vetoes and require localization of the rival loss before using these interventions to guide construction.
