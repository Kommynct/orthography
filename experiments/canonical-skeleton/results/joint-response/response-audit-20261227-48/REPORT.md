# E21 · Execution failure after measurement

[Protocol](https://github.com/Kommynct/orthography/blob/0c0d413503a6fc76574d904f6c506c3602820f36/experiments/canonical-skeleton/TURN_DISTRIBUTION.md) · [Source](https://github.com/Kommynct/orthography/commit/0c0d413503a6fc76574d904f6c506c3602820f36) · [Request](https://github.com/Kommynct/orthography/commit/8364f98a3b0349b9e9a1d982fb386f6bfd945926) · [Run 52127166947](https://github.com/Kommynct/orthography/actions/runs/52127166947) · [Archive](https://github.com/Kommynct/orthography/commit/50a55e44911d95aba3566fa5b57ca1a5c3b3940d)

**No admission or scientific interpretation.** [Failure](failure.json) · [Stack](error.log) · [Tests](tests.log) · [Progress](progress.jsonl) · [Provenance](provenance.txt) · [Preflight](preflight.json) · [Seals](sealed.json) · [Transactions](transactions.json) · [Sums](SHA256SUMS)

Job 161185291188, public GitHub-hosted Ubuntu 24.04 X64, image 20261129.29.1, attempt one, pinned actions, contents write only. CPython 3.13.5, locked dependencies and all three fonts verified. 896 input pins and 899 recorded hashes. All 409 tests in 85 modules passed in 76.995 s. Start, 44-file seal, preflight and challenge commitments match the log in order. The two-lane search and transaction stages returned normally. The supervisor recorded a failure at verification, 312 s into the experiment, with child peak 2,831,192 KiB. The direct archive child adds 270 files plus manifest, including 148 PNG entries, both sets of measurements, restart files, independent crossings, stability data and exact restoration to empty bytes on all five arms.

The new [post-audit assertion](https://github.com/Kommynct/orthography/blob/0c0d413503a6fc76574d904f6c506c3602820f36/experiments/canonical-skeleton/verify_collective_transaction.py#L797) compared JSON lists with in-memory tuples. The router builds groups with itertools.product. Its row detail preserves those tuples. Preflight reads the selected tags from JSON. The formats compare unequal even with identical entries. Earlier checks already compare the list to list(chosen) for each reconstructed decision. My regression exercised the early record only. It missed the post-audit comparison. The exception prevented the final summary, verification, dependence analysis and composite turn plate. The original measurements and per-arm galleries remain available.

| Arm | Submission | Development |
|---|---|---|
| A | [Views](A/GALLERY.md) | [All alternatives](A/search/GALLERY.md) |
| B | [Views](B/GALLERY.md) | [All alternatives](B/search/GALLERY.md) |
| C | [Views](C/GALLERY.md) | [All alternatives](C/search/GALLERY.md) |
| P | [Views](P/GALLERY.md) | [All alternatives](P/search/GALLERY.md) |
| H | [Views](H/GALLERY.md) | [All alternatives](H/search/GALLERY.md) |

Freeze a separate archive-only verification. Check types, entries and order explicitly across the serialization boundary. Regress mismatched entries as well as equal list and tuple forms. Bind the original run and every original input and output. Use a disposable copy and retain only new derived evidence. No reactivation, draw, rerendering of candidates, refitting or new scores. Require the original full checks and visual review before any interpretation. Preserve this failure even on successful verification. Keep Stage 4 open.
