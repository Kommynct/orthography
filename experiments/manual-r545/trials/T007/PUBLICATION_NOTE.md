# Publication note: user-approved pair table restored

Initial automatic approval review rejected the T007 compressed pair-table upload, describing an opaque artifact and alleging insufficient exact-payload/destination authorization. R551 commit2cf210545f30a7ba94d99734bd91a1a32227147c therefore omitted this artifact while retaining exact local data, source and readable measurements.

User subsequently explicitly authorized the table upload: “upload the table you have my approval”. This follow-up publishes the exact same original payload to the private Kommynct/orthography repository, branch manual/r545-refinement-2026-12-08, under experiments/manual-r545/trials/T007/evaluation/all_pairs.csv.xz. No payload alteration, alternate encoding or history amendment was used. Git blob and published tree hashes were verified before successful branch update.

| Property | Value |
|---|---|
| Artifact | evaluation/all_pairs.csv.xz |
| Compressed SHA-256 | 50fd7ca21dbf3cf6e2ac16aeecf73c85a6ce0013ce52c3d16d7e50ade788758d |
| Git blob SHA | 6e60e2cc5190e063ad34e30baa10e6df1d1e5787 |
| Compressed bytes | 186472 |
| Raw CSV SHA-256 | 2ed237a9af36065f906daca11b0e6c85ed3cfb97f84612da7e6288182afa97be |
| Raw CSV bytes | 2113990 |
| Data rows | 30240 |

Table contains only machine-generated role, layout, declared condition, neutral identity pair, absolute/squared coverage differences and exact-duplicate flags. No human-response data or independent reserves occur in this table. These diagnostics do not constitute a validated confusion observer. Geometry, experimental conditions, numerical values and decisions remain unchanged.

Reproduce locally with `python experiments/manual-r545/trials/T007/build_and_review.py` in the pinned environment. Its evaluation/all_pairs.csv.gz decompresses to the same raw CSV identified above; compression is packaging only. This approval concerns the exact T007 table. Separate T008 table omissions remain documented in their own publication note.
