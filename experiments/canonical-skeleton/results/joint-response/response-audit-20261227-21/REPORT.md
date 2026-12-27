# R5. Four hidden crossings share two obstructions

[Protocol](https://github.com/Kommynct/orthography/blob/5acb6db82fdc9cf2bfe2cedddd13ba65b19c8eba/experiments/canonical-skeleton/HIDDEN_BATCH.md) · [Specification](https://github.com/Kommynct/orthography/blob/5acb6db82fdc9cf2bfe2cedddd13ba65b19c8eba/experiments/canonical-skeleton/opportunity_spec.json) · [Source](https://github.com/Kommynct/orthography/commit/5acb6db82fdc9cf2bfe2cedddd13ba65b19c8eba) · [Request](https://github.com/Kommynct/orthography/commit/cb6864d98ea06ccaacb56cadec175a8f3d9932c3) · [Run 52063724841](https://github.com/Kommynct/orthography/actions/runs/52063724841) · [Archive](https://github.com/Kommynct/orthography/commit/d786b753a4f742009be3bfdf3950b7697a44934b) · [Manifest](SHA256SUMS)

**No verified opportunity.** On one signed source, all four hidden crossings passed through nine offsets and failed the full test. Both second edits independently missed the junction requirement in four views. The numerical solver did not run. [R3](../response-audit-20261227-19/REPORT.md) remains the only blind coupled repair. Retire the entire batch and both perturbations.

![A0, A1, B0 and B1 in order](batch/controls.png)

![Four corners of the selected reference](reference/controls.png)

![Both signed source probes](response/controls.png)

[Crossing and every pair](batch/GALLERY.md) · [All four corners, axes, views, placements and conflicts](reference/GALLERY.md) · [Radius response](response/GALLERY.md) · [Held overlays](reference/transfer/GALLERY.md)

## What changed on the same source

| Crossing | Through nine | Through seventeen | Full | Flags | Worst 14 px raw offsets |
|---|---:|---:|---:|---:|---|
| A0 B0 | .727931 | .744730 | .744730 | 56 | 16, 16 |
| A0 B1 | .737013 | .745753 | .745753 | 76 | 16, 15 |
| A1 B0 | .727931 | .744924 | .745104 | 70 | 32, 16 |
| A1 B1 | .737013 | .745977 | .746139 | 104 | 32, 15 |

All peaks used transform 960. At fixed B, changing A switched 586 or 601 winners. At fixed A, changing B switched 1,519 or 1,585. No pass flip at the pair level. [Selection](batch/measurement.json) bound A0 B0. [Independent replay](batch/verification.json) confirmed the draw, crossing, selection and identical exported paths and pixels in 11, with zero directional discrepancy. Same-site pairs had unresolved axis keys and exact optical copies. They are nuisance comparisons only. The batch has 14,377 directional ties, 26,144 within 1e−12 and 6,380 near direction ties.

The [support record](batch/batch-guards.json) distinguishes these changes from the failure. The two right junctions were at 13.463276 and 13.465187, about .009 analysis pixels apart. Both landed at 12.421875 after removing offset 21, more than one cell unit away. At 25 the left junction failed instead. Raw and minimized views at 14 px shared both losses. The two counters survived and topology counts remained correct. The visible location and linkage test rejects both. Minimum peak alone could not certify a reference.

## What carried through

| Arm | Axis | Through nine | Full | Flags | Held peak alone |
|---|---:|---:|---:|---:|---:|
| 00 | .795311 | .835274 | .846306 | 6,535 | .848765 |
| 10 | .894593 | .957988 | .958998 | 6,535 | .941084 |
| 01 | .795311 | .875663 | .883648 | 13,070 | .869105 |
| 11 | .639952 | .727931 | .744730 | 56 | .733172 |

[Ordinary verification](verification.json) · [Moves](reference/control.json) · [Changed winners](reference/turnover.json) · [Held replay](reference/transfer/restart.json) · [Combined moves](reference/transfer/moves.json)

All initial failures were on 0–2. Member 1 was clear. Either first step broke every shared pass. Of 6,535 shared rows, 6,479 came back in 11. [Row 545](reference/lost-11.png) went .421569, .930529, .864112 and .744730. The direct change cleared all initial failures with .101575 less worst excess but lost 56 of 26,140 incident passes. The second steps cleared 6,479 and 13,014 failures without new ones, yet the second edit missed support. No protected transaction. Ten exact rollbacks across the two rules. Zero fixed drift. Direct turnover was 32,675 winners and 25,185 directions. Ordinary directional ties numbered 46,419 exact and 70,419 within 1e−12, with two near ties between directions.

**Strongest counterevidence.** The 192 unseen transforms alone passed 11 and produced no new failures on any arm. They raised 7,888 scores on 11. The combined rule retained all 56 failures and the support veto. The [held table](reference/transfer/turnover.json) had 19,614 exact and 21,210 near directional ties, zero near direction ties and 32,671 changed direct winners, including 25,331 direction changes. No claim of solver transfer.

Four ordinary groups cleared physical, legacy, axis, exported region, exact optical copy and topology checks, including 24 full two-way region registrations with minimum residual .194448. Only 00 and 10 retained all required support. Both [signed layers](response/verification.json) were active. Each radius perturbation changed both sweep envelopes, fine and exported ink while leaving the axis sampling, 33 renders and all masks unchanged. I inspected the exports, generating axes, all distinct 33-position views, raw and minimized masks, witnesses and overlays, including failures. The bridge visibly shortens in thinning even as both openings remain. Preserve the support veto. No additional visual rejection.

## Evidence and decision

[275 tests](tests.log) in 51.280 s. The [provenance](provenance.txt), logged [entropy commitment](batch/entropy.json), 141 checksummed entries and 26,492,770 archived bytes agree with the direct request and result-only archive. Attempt one on public GitHub-hosted Ubuntu 24.04 X64 image 20261129.29.1, Python 3.13.5, locked packages and verified fonts. [265 s](elapsed-seconds.txt) excluding tests. Batch primary and replay 35.192 and 36.171 s, ordinary 78.222 and 65.203 s, held 6.261 and 5.661 s. Peak reported 578,052 KiB. 396 primary reuses, 1,056 actual renders including fresh restarts and probes, 3,168 masks of each type. Each scorer used 796 cloud requests with 192 hits for 72,120,000 transform scores, then 3,184 requests with 2,086 hits per grid for 238,720,800 and 38,195,328. Across 352,890 rows, 705,780 directional maxima and as many selected scores agreed within 1.45e−15 with identical flags. Shared physical stack, independent reductions.

**Next.** Replace nuisance resampling with a physical displacement of the openings and junctions on one new source. Keep a matched draw from this design. Use observed support as well as the full pair screen before selecting one reference for complete verification. Preserve the isolated R3 solver, every factorial and rollback, the held grid and the budget. This tests access in the generator. It cannot turn this draw into a verified opportunity or train the constructor. No population inference, construction from empty, reading or formal qualification.
