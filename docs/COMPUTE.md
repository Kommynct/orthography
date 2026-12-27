# Execution and recovery

ChatGPT and GitHub integration only. Project code, tests and scoring run only on verified free public GitHub-hosted CPUs. No owner hardware, local execution, paid capacity, self-hosting, schedules or automatic retries. If unavailable, preserve pending work and defer. Keep restricted data out of public logs and archives.

## Before a run

1. Resolve `Kommynct/orthography` branch `experiment/canonical-skeleton-local-v1` explicitly. Check visibility, live SHA, intervening commits, existing evidence, request ID, run and archive. The default branch, generic CI planner and old request files cannot establish current status.
2. Read the [experiment guide](RESEARCH.md) and actual workflow. [Response audit](../.github/workflows/response-audit.yml) is the reviewed pattern for joint controls. Its mode, parent, hashes, request and output path are specific to one experiment. Never dispatch it unchanged for a new question.
3. Make one source commit on the verified base. Include frozen protocol, code, tests, checkpoint and reviewed workflow. Check exact parent, trigger, attempt 1, public hosted runner, minimal permissions, SHA-pinned actions, architecture, runtime, locked dependencies, fonts, input manifests, fresh output, time and storage bounds, regression and independent verification steps, failure archive and push guard. Update **every affected pin**, including the checkpoint, roadmap and architecture review. Verify the checked bytes. Retain old pins at their original commits.
4. Check the source diff and read back the committed files. Use expected-head fast-forward writes only. If HEAD moved, inspect the changes and rebuild dependent pins. Never force or overwrite. Then commit only the exact fresh request as its direct child. For response audit use [this path](../experiments/canonical-skeleton/response-audit-request.json), the approved schema, mode, unique ID, source SHA, `protected: never_read` and the workflow's commit marker. **That push triggers execution.** Verify the commit, tree and single-file diff before publishing it.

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
