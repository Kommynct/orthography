# Fixed-witness report recovery

[Attempt 1](https://github.com/Kommynct/orthography/actions/runs/50060977564), [8 tests](tests.log), [failure](error.log). At line 223 of [source](https://github.com/Kommynct/orthography/blob/294a446bb1c154123f083de775179c0d062f0a85/experiments/canonical-skeleton/witness_attribution.py#L223), the per-arm dictionary used the same key for the fixed-model error distribution and the maximum fixed score. The job stopped before saving arrays or a summary. No scientific result credited.

Rename the error field to fixed_error, retain fixed for the maximum and regression-test both in one record. All measurements, budgets, source data, controls, tolerances and the [frozen decision](../../../WITNESS_ATTRIBUTION.md) are unchanged. One reviewed ten-minute recovery job repeats deterministic reconstruction because no intermediate arrays survived. Verify both original manifests, the finite audit and this failure. Count these attempts once.
