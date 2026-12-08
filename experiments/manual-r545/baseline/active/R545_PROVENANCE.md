# R545 sources and editable geometry

`R545_geometry.json` is the authoritative set of stored paths and manual lineage. `R545_vectors.svg` contains 62 editable alphanumeric forms, with full SIL OFL 1.1 text, copyright and per-identity source attribution embedded in its metadata. `R545-proof.ttf` is a 63-codepoint rendering fixture: letters, digits and space.

The current 36 base forms draw from 19 font families. `source_provenance.json` contains 23 source-font records after merging retained history, with current per-identity source codepoints and path hashes. Source codepoints identify visual ancestry; English output encodings remain unchanged. Global assignment optimization is deferred.

This round's current replacements are:

| Slot | Inventory index | Source |
|---|---:|---|
| m |907| NotoSansOldSouthArabian-Regular, U+10A64 |
| n |657| NotoSansRunic-Regular, U+16CB |
| q |908| NotoSansOldSouthArabian-Regular, U+10A6D |
| s |92| NotoSansGlagolitic-Regular, U+2C27 |
| 5 |874| NotoSansMedefaidrin-Regular, U+16E66 |

Exact source binaries match archived hashes and embedded OFL notices. Source-path reconstruction matches stored commands within documented coordinate rounding. The Old South Arabian binary shared by 907/908 has SHA256 `e6cc76f093f7ae30373701f18f061bd7941841fb3775041c9c343b47e96c5d05`. Native proof registries and source notices are indexed in `../research/R543_decisions.md` and `../research/R544_m907/manifest.json`.

R543–R545 use explicit selections and affine fits of existing outlines, plus restoration of the previous V. Historical manual edits and reflections remain in the earlier recipes. No automated geometry synthesis was used. Stored paths suffice to rebuild the current fixture without collecting original source-font binaries.

All 26 uppercase bodies are identical to their lowercase partners, followed by the existing 75-unit-gap, 100-unit-thick overline. Historical `selected_geometry.json` remains the unchanged R534 recipe input. `CURRENT.json` points to R545. R542's former provenance snapshot is retained at `../history/R542_source_provenance.json`; original lean evidence remains unchanged.
