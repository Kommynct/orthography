# R4. A failed reference before search

[Protocol](https://github.com/Kommynct/orthography/blob/687706fe5322a4391e499abb3064da29baf72ebb/experiments/canonical-skeleton/TRANSFER_RECOVERY.md) · [Specification](https://github.com/Kommynct/orthography/blob/687706fe5322a4391e499abb3064da29baf72ebb/experiments/canonical-skeleton/opportunity_spec.json) · [Source](https://github.com/Kommynct/orthography/commit/687706fe5322a4391e499abb3064da29baf72ebb) · [Request](https://github.com/Kommynct/orthography/commit/a7804090fc4680174c0757bfaa3c48a9b7837259) · [Run 52062340056](https://github.com/Kommynct/orthography/actions/runs/52062340056) · [Archive](https://github.com/Kommynct/orthography/commit/6319c3b8b4ae24bad8c9a477e47e9a3df916985b) · [Manifest](SHA256SUMS)

**No verified opportunity.** The proposed hidden change fixed 6,537 rows and broke 16 previously passing comparisons. It was rejected and restored. No solver, replay, prediction or held grid ran. [Stage 3](../../../STRUCTURAL_IDENTITY_SPACE_ROADMAP.md) remains open. This draw contributes neither a success nor a failure to blind replication.

![Four hidden groups from the signed start](reference/controls.png)

![Both radius probes](response/controls.png)

[All exports, axes, masks, placements and overlays](reference/GALLERY.md) · [Signed displacement panels](response/GALLERY.md) · [Decisions](reference/control.json) · [Verification](verification.json)

| Arm | Axis | Nine offsets | Seventeen offsets | Full | Failed rows |
|---|---:|---:|---:|---:|---:|
| 00 | .794505 | .829340 | .834681 | .842269 | 6,537 |
| 10 | .904163 | .959886 | .959886 | .964316 | 6,535 |
| 01 | .794505 | .864948 | .882764 | .882764 | 13,072 |
| 11 | .640689 | .723515 | .739049 | .742500 | 16 |

The start failed on all 6,535 rows of 0–2 and two rows of 0–3. Member 1 was clear. The [start peak](reference/pair-0-2.png) was 2→0 at 18 px minimized, offsets 29 and 24, transform 960. Both single edits broke all 6,535 shared passes. Of those, 6,519 came back with both edits. The others were all crossed 14 px raw or minimized rows. [Row 1070](reference/lost-11.png) went .400631, .946385, .865515 and .742500 at 14 px raw, 00 through 11. The last winner was 0→1, placements 32 and 13, transform 984. A check ending at seventeen offsets would miss this obstruction.

The strongest counterevidence is the direct drop of .09976943 in worst excess, with all physical, legacy and persistence checks clear. But 16 losses among 26,138 incident passes bar even protected progress on that edge. The isolated 10→11 and 01→11 steps made protected progress, clearing 6,519 and 13,056 rows with no new failures. Neither finished. All five transactions rolled back byte for byte. Fixed drift was zero on both calculations. [Turnover](reference/turnover.json) records 32,675 changed winners and 24,312 direction changes for 00→11, 44,508 directional ties overall, 66,146 within 1e−12 and zero near ties between directions.

[Both signs](response/verification.json) changed both sweep envelopes, fine and exported ink. Each ±2⁻²⁸ response changed those four regions by positive area while the axis clouds, all 33 renders and every mask were unchanged. This establishes the local plateau only. All four corners passed the supported axis and region distinctions and continuous two-way registration on all six pairs per arm. Minimum reported residual .196283. Each member retained all 198 extractions. Both interventions and all switch sites checked. I reviewed all groups and probes, including the offset panels, raw and minimized masks, axes, matched rows and pair overlays. The opening, two connected openings, projecting stem and junction survive at 14 px. Minor thinning variations on the line do not supply a distinction. No separate visual veto.

[271 tests](tests.log) passed in 37.675 s. [Provenance](provenance.txt) and 91 manifest entries agree with the source, direct request tree, attempt 1 and result-only archive. Public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, Python 3.13.5, locked packages and verified fonts. [141 s](elapsed-seconds.txt) after tests. [Primary](reference/summary.json) 62.295 s and [restart](reference/restart.json) 47.095 s, peak reported 578,684 KiB. Including both probes twice, 908 renders and 2,724 masks of each type after 280 primary reuses. Each scorer requested 3,184 clouds with 2,105 exact hits and 230,408,400 directed transform scores. Across 156,840 rows, 313,680 directional maxima and as many selected scores agreed within 1.0e−15 with identical threshold flags. The renderer and physical checks are shared.

**Decision.** Retire this draw. A single failed witness cannot exclude another hidden solution for the same start. Vary the hidden interventions independently in one fixed crossed batch, preserving identical starting bytes. Check the actual pair at all placements before committing to one complete reference factorial. Archive the entire screen. Preserve the ordinary reference gate and the blind solver unchanged. Require disjoint replication, the plateau and separate held-transform evidence. No redraw, no additional solver attempts, no general impossibility or reading inference.
