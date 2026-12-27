# D7c. Keep all pins within the shell step limit

[Failure](results/joint-response/response-audit-20261227-02/REPORT.md) · [D7](FORK_REPAIR.md) · [Precision correction](FORK_REPAIR_PRECISION.md)

Freeze those two protocols unchanged except for request identity and preflight. Replace the repeated inline file tests with a [pinned input list](../../ci/response-audit-inputs.txt). Check its own blob before using it. Retain all 137 prior paths, updating only changed files, and verify every referenced SHA256SUMS in its directory. Keep the explicit lock digest, environment, request, checkpoint, trigger, archival guard, resource limits and all four scientific invocations. Check step lengths and path coverage before publication. Reject an invalid source run before dispatch and regress the shell limit and manifest structure in the test suite. No project measurement ran in D7b. No outcome informed this correction.

Source parent c758cca7a1ba39bda2f8cf09aa2ada27a5eb05e8. Request response-audit-20261227-03, mode fork-repair-preflight. One reviewed push, public hosted CPU and attempt 1 only. Any new failure requires its own cause and prospective decision. Never replay the rejected requests.
