# 0001: Persistent backend-neutral research

Historical decision record. Superseded where execution routing or owner setup differs from current `docs/COMPUTE.md` and `AGENTS.md`. No owner billing setup or dedicated worker is required; temporary ChatGPT compute is the preferred fallback, with explicit hosted dispatch only.

Status: implemented locally; hosted setup unverified.

Problem: chat-scoped execution forced repeated archives, short timeouts, manual reconstruction, serial jobs and missing checkpoint state. Rejected candidates sometimes received favorable proxy scores; repeated compute did not fix observer validity.

Decision: Git is the source/evidence store; Actions are an optional executor. Exact committed requests, independent regression profiles, bounded matrix jobs, read-only compute, create-only publication, portable local worker, versioned metrics, append-only fixtures and explicit resumable state. Scientific acceptance remains independent. No auto-promotion, no quotas for glyph structure, no automatic broad retraining or uncontrolled compute. Preserve all Phase 109 bytes. Reuse means prior evidence, not a new experiment.

Rejected alternatives: public repo for free minutes (privacy/data terms); external proprietary experiment tracker (extra dependency/credentials); unbounded scheduled synthesis (cost and false progress); automatic dependency upgrades (changes numerical protocol); splitting alphabet optimization across letters (violates joint construction); caching results by seed alone (invalid provenance); deleting historical failed fixtures to reduce Git size (regression risk).

Consequences: one-time private repo initialization and optional runner setup; GitHub's account budget and permissions require owner configuration. Nix package closure differs from original reference; hosted wheel and native-font parity require first-run verification. Git grows with retained evidence; review large files and use a private content-addressed external store only if necessary. New solver code must implement checkpoint serialization; transport is provided, existing archive is immutable.
