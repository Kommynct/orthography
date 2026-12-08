# Publication note: pair-table artifact omitted

Automatic approval review rejected upload of the T007 compressed pair table, describing it as a large opaque artifact and alleging insufficient exact-payload/destination authorization. The authorized project remains on the private Kommynct/orthography experiment branch; no human-response data or independent reserves occur in these tables.

The rejected payload was not retried, re-encoded or uploaded indirectly. Exact local data remain retained. This omission changes publication packaging only; no geometry, experimental condition or numerical result was changed.

| Omitted path | Compressed SHA-256 | Bytes | Raw CSV SHA-256 | Rows |
|---|---|---:|---|---:|
| trials/T007/evaluation/all_pairs.csv.xz | 50fd7ca21dbf3cf6e2ac16aeecf73c85a6ce0013ce52c3d16d7e50ade788758d | 186472 | 2ed237a9af36065f906daca11b0e6c85ed3cfb97f84612da7e6288182afa97be | 30240 |

Each table contains machine-generated role, mode, condition, neutral identity pair, absolute/squared coverage differences and exact-duplicate flags. Published readable measurements, unfavorable diagnostic examples, source SVGs, protocols, visual evidence and evaluator remain available. The retained local table is diagnostic evidence, not a human-confusion model.

## Reproduce locally

Run `python experiments/manual-r545/trials/T007/build_and_review.py` in the pinned environment. The evaluator writes `evaluation/all_pairs.csv.gz`; its decompressed CSV is the raw table identified above. Compression is packaging only.
