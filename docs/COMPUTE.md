# Execution and recovery

ChatGPT and GitHub integration only. Project code, tests and scoring run only on verified free public GitHub-hosted CPUs. No owner hardware, local execution, paid capacity, self-hosting, schedules or automatic retries. If unavailable, preserve pending work and defer. Keep restricted data out of public logs and archives.

## Before a run

1. Resolve `Kommynct/orthography` branch `experiment/canonical-skeleton-local-v1` explicitly. Check visibility, live SHA, intervening commits, existing evidence, request ID, run and archive. The default branch, generic CI planner and old request files cannot establish current status.
2. Read the [experiment guide](RESEARCH.md) and actual workflow. [Response audit](../.github/workflows/response-audit.yml) is the reviewed pattern for joint controls. Its mode, parent, hashes, request and output path are specific to one experiment. Never dispatch it unchanged for a new question.
3. Make one source commit on the verified base. Include frozen protocol, code, tests, checkpoint and reviewed workflow. Check exact parent, trigger, attempt 1, public hosted runner, minimal permissions, SHA-pinned actions, architecture, runtime, locked dependencies, fonts, input manifests, fresh output, time and storage bounds, regression and independent verification steps, failure archive and push guard. Update **every affected pin**, including the checkpoint, roadmap and architecture review. Verify the checked bytes. Retain old pins at their original commits.
4. Check the source diff and read back the committed files. Use expected-head fast-forward writes only. If HEAD moved, inspect the changes and rebuild dependent pins. Never force or overwrite. Then commit only the exact fresh request as its direct child. For response audit use [this path](../experiments/canonical-skeleton/response-audit-request.json), the approved schema, mode, unique ID, source SHA, `protected: never_read` and the workflow's commit marker. **That push triggers execution.** Verify the commit, tree and single-file diff before publishing it.

## Regression coverage and recovery evidence

The [audit guard](../ci/audit_guard.py) runs only inside the reviewed public job. Preserve the order of the existing modules in the [roster](../ci/response-audit-tests.txt) and append every new case by its fully qualified unittest ID. Use a reviewed list because unrelated modules in this checkout cover other exposure regimes. The guard verifies the direct source diff, every top-level experimental Python file, the previous input set and all inherited test identities. The manifest and workflow have separate pins. Keep checkout depth at least three so both parent comparisons are available. Verify the output directory is absent. A dropped ID, duplicate, skipped case or mismatched transcript blocks the draw. For an intentional future migration, document the replacement coverage and review the transition explicitly.

Preserve stdout commitments, stderr on failure, full tests.log, provenance.txt and progress.jsonl. The latter records ordered phase starts, returns, child CPU usage and the running child memory high-water mark for each supervising process. Use the difference of monotonic nanoseconds for elapsed time. An unmatched start identifies the interrupted phase. Verify coverage before the first draw, the submission seal before the independent draw and each audit before its restart. These operational checks do not certify a scientific result. Keep phase timings outside proposal responses and permutation histories. Compare only like work when attributing a change in cost.

## Checking submissions before the challenge

For fresh collective construction, [the transaction](../experiments/canonical-skeleton/collective_transaction.py) verifies the existing seal, then runs [preflight](../experiments/canonical-skeleton/verify_collective_transaction.py) before drawing the unseen transforms. Match the printed start, seal, preflight and challenge digests in that order. The compact preflight.json covers request inputs, both canonical response receipts, recorded imports and isolation, table accounting, selected bytes and A/P history. Check it against the final verification. Keep all post-audit checks. Drift stops the run without substituting an arm or redrawing. A scientific failure in development still receives the full audit. [Boundary controls](../experiments/canonical-skeleton/test_submission_preflight.py) include a deliberately poor submission.

## Current compatibility evidence

The collective-four plan ends with [endpoint accounting](../experiments/canonical-skeleton/live_targets.py) after independent verification, turn review and stability evidence. It reads the four sealed search responses and their separately reconstructed crossing arrays. Check the inputs against the archive manifest, all four group hashes, A/P canonical equality and 3,524 group instances with 112,768 subset checks in targets.json. Each arm's own targets.json preserves its original label order. Contrast rows use the canonical order and separate the edited source from the pivot. A null measurement remains unknown. An interrupted analysis cannot certify a run. No access from the proposer and no new draw.

## Archive-only questions

Use a distinct reviewed mode when an exposed comparison needs no construction or audit. Bind AUDIT_ID, AUDIT_MODE and SOURCE_PARENT once in the workflow. The guard routes only exact request modes to an explicit tuple of pinned modules. For placement-coverage it runs only [archived table analysis](../experiments/canonical-skeleton/placement_coverage.py) after the full regression suite. Its [frozen sources](../experiments/canonical-skeleton/placement-sources.json) identify the five inputs to E16. Keep this analysis out of constructor imports. For a new study review its own frozen domain, expected coverage, cost and independent control. For fresh construction require collective-four, restore its 600 s experiment ceiling and verify the full draw, audit, restart and rollback path.

[Repair targets](../experiments/canonical-skeleton/REPAIR_TARGETS.md) uses the repair-targets route for one frozen study. Run only its [reader](../experiments/canonical-skeleton/repair_study.py) after tests. Check both purchased prefixes against the independent tables. Evidence for E21 is split between the original measurement archive and the recovery receipt. Count it once. No candidate draws.

[Sealed recovery](../experiments/canonical-skeleton/SEALED_RECOVERY.md) applies only to the exact complete measurements named in its binding. It runs the downstream verifier on a temporary copy after the full suite, without requesting another draw or scoring another candidate. Preserve the failed job, correction and derived evidence separately. Any other recovery requires a separately reviewed binding, complete available evidence and regression for the cause. Do not manufacture missing scores, masks, restart or submission history.

Checkout leaves no persistent credential. After diagnosis the job checks for tracked drift and irregular output, seals all regular files under the new directory and checks the staged file count and scope. Only the publishing step receives the push credential. It rechecks the live head and the single archive parent. Failure evidence follows the same path when available. Check the actual outcome, manifest and any failure.json even if publication succeeds.

## Follow one request

Find the push run by request SHA, branch and workflow. Link its exact URL immediately. Keep the branch unchanged until the job's archive push finishes. A missing run listing is no reason to issue a second request.

- **Standard session** — end the turn once linked if the next decision depends on completion. Resume when the user asks.
- **User-invoked persistent Astra session only** — wait efficiently for that run, verify and continue. Prefer a completion signal, otherwise use sparse checks with backoff within the job budget. No busy polling, new scheduler or automatic follow-up dispatch.

## Verify or recover

Match source → request → run → archive, including attempt, actual image, installed packages, checksums and result-only diff. Check archived tests, output identity, completeness, verification and visuals against the frozen protocol. The job can archive a failure. A green job alone establishes no scientific result. Pin the previous manifest and recheck its contents in Actions before reuse.

On interruption, inspect the branch and existing runs first.

| Latest verified evidence | Resume action |
|---|---|
| Source only | Recheck protocol, pins and absence of a matching request before publishing the intended request |
| Request without a known run | Resolve by SHA, event and workflow. Inspect trigger and eligibility before diagnosing a missing dispatch |
| Pending run | Follow that run under the session rule above |
| Finished run | Check its conclusion and archive, including setup or test failure. Record the decision before new research |
| Archive already interpreted | Confirm the checkpoint, then address its first open decision |

Recover the exact evidence where possible. For missing archives preserve available logs, IDs, failed step, partial coverage and cause in Git without restricted payloads. Never manufacture a completed artifact. Stop interpretation on drift. A correction needs documented cause, a prospective amendment, regression and new reviewed request. No rerun button or duplicate request.

[Prior generic CI and recovery reference](https://github.com/Kommynct/orthography/blob/42581487b9c3093fdec410b9d91592198802d401/docs/COMPUTE.md) · [Historical infrastructure](INFRASTRUCTURE.md). Historical backend instructions carry no execution authority.
