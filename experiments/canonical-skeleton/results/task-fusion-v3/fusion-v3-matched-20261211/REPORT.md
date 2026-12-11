# Matched geometry v3 — exposed development only

No observer or solver qualification; synthesis paused. German sealed and former Sable HOLD not reread.

Result SHA256: 95eff028f048cd06692e88410643c5d33195edbe79912405c561089425500370

| Model | Collins wrong NLL | Sable-Meyer wrong NLL | Collins Brier | Sable-Meyer Brier |
|---|---:|---:|---:|---:|
| optical_C_to_S | 1.803441 | 1.196565 | 0.746577 | 0.037765 |
| optical_S_to_C | 1.825592 | 1.153913 | 0.747799 | 0.037764 |
| optical_separate | 1.803441 | 1.153913 | 0.746577 | 0.037764 |
| optical_shared | 1.803473 | 1.195496 | 0.746572 | 0.037765 |
| pixel_C_to_S | 1.826834 | 1.259626 | 0.747454 | 0.037751 |
| pixel_S_to_C | 1.841283 | 1.259947 | 0.748530 | 0.037758 |
| pixel_separate | 1.826834 | 1.259947 | 0.747454 | 0.037758 |
| pixel_shared | 1.826875 | 1.259535 | 0.747457 | 0.037751 |
| prior_separate | 1.803441 | 1.259947 | 0.746577 | 0.037758 |
| uniform_wrong | 2.079442 | 1.609438 | 0.767796 | 0.037849 |

Source raster/matrix hashes, parity checks, reader intervals and pair-risk tails are preserved in results.json. The two observed task-family cells remain rank-deficient. A common image pipeline does not establish physical viewing parity or independent validation.
