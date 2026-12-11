# Exposed-only geometric transfer v2

**NO independent qualification. German sealed, Sable HOLD uninspected, synthesis paused.**

Source results reflect Collins 9-way visual identification and Sable-Meyer 6-way delayed matching. Scores are never merged across these tasks.

Protocol: TASK_FUSION_V2_PROTOCOL.json; v1 baseline preserved.

Result SHA256: d508ef82ba24ea8753419266c64c299668d5eb64eca245c86ecdb320930463dc

| Model | Collins wrong NLL | Sable-Meyer wrong NLL | Collins Brier | Sable-Meyer Brier |
|---|---:|---:|---:|---:|
| iqr_equal_family | 1.837265 | 1.274179 | 0.748672 | 0.037753 |
| iqr_separate | 1.803441 | 1.259947 | 0.746577 | 0.037758 |
| iqr_shared | 1.803525 | 1.387416 | 0.746569 | 0.037755 |
| iqr_transfer_collins_to_sable | 1.803441 | 1.390745 | 0.746577 | 0.037755 |
| iqr_transfer_sable_to_collins | 1.861002 | 1.259947 | 0.750485 | 0.037758 |
| rank_separate | 1.806064 | 1.448427 | 0.745466 | 0.037813 |
| rank_shared | 1.806045 | 1.439557 | 0.745473 | 0.037811 |
| raw_separate | 1.803441 | 1.259947 | 0.746577 | 0.037758 |
| uniform_wrong | 2.079442 | 1.609438 | 0.767796 | 0.037849 |

## Shared-parameter decision

Shared normalized beta minus original separate wrong-NLL: Collins +0.000083; Sable +0.127469. Negative is better.
Reader-paired bootstrap intervals and pair support are in results.json. Bootstrap does not measure source-family uncertainty.
No new source-family prescore. No observer or solver gate passed.
