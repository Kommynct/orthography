# Unfamiliar pseudo-Sloan human confusion data — source access request

**Status (2026-12-11):** DRAFT ONLY. Not sent; not permission to access restricted student records. Exact study cited: Ramamurthy et al., *Current Biology* (2026), DOI 10.1016/j.cub.2026.04.055. Published lead contact: Mahalakshmi Ramamurthy, maha10@stanford.edu. Public [experiment code](https://github.com/yeatmanlab/roar-mep/tree/34d10909676796ff14d9a55b5fa21fba45d8c889) and [analysis aggregates](https://github.com/yeatmanlab/Visual-Tasks-as-Language-agnostic-Early-Identification-Measures-of-Reading-Challenges) already inspected.

## Draft request to study authors

**Subject:** Request for permitted de-identified trial-level MEP pseudo-letter responses

I am researching computational prediction of visual identity confusions in unfamiliar glyphs and would like to reproduce the six-alternative pseudo-Sloan MEP identification condition in your 2026 *Current Biology* paper.

The publication links to OSF project `85h6e`. Anonymous read-only requests to its node and osfstorage file-listing API both return HTTP 401. Is there an intended public download link, view-only token, or alternative archive for the de-identified **trial-level** MEP-P responses? The GitHub analysis release contains participant-level ability and percent-correct aggregates, but those cannot reconstruct mistaken identities.

If a trial-level share is permitted under consent and institutional policy, the minimum useful fields would be: anonymized participant/run identifiers; trial index; MEP condition/variant; rendered stimulus string; target and cue position; offered choice identities in display order; actual selected choice (button index or decoded symbol); response correctness; display duration and available rendering/version metadata. The public `roar-mep` source already records `test_response`, `isPseudoSloan`, `isGeneric`, `stimulusString`, `choicesString`, `cueLocationIdx`, `correctResponse`, `correctResponseIdx`, and the button-index `response`. No school, class, directly identifying child metadata or private cloud credentials are requested.

An existing aggregate 6×6 target-by-selected-response table **per condition and anonymized reader** would also be useful if release of individual trials is not allowed, provided the number of target opportunities per row and the exact stimulus versions are retained. I would respect any approved research-use restrictions. If these records cannot be shared, confirmation of that would clarify the availability of a valid public benchmark.

The intended use is prediction of held-family confusion distributions; no new children would be assessed using this dataset.

## Specific deployed-version question

The current pinned public `roar-mep` code imports and executes **24 two-character trials plus 16 conditional four-character trials**, and never loads its published six-character CSVs. The `configTaskInfo()` prose advertises six-character blocks, which does not match the actual imports. Please confirm which experiment revision was deployed for the 2026 cohort, whether six-character trials were administered in that deployment, and whether responses were filtered by the `>4 correct in the initial 24` stopping rule. This determines the correct set of target-response opportunities. No request has been sent.

## Intake and independent-validation constraints

- A reply or public data link does **not** authorize use of restricted records; obtain explicit terms/IRB permission before importing.
- Record exact source version/commit, condition, glyph outline hashes and display geometry independently from child responses. Preserve reader partitions and avoid overlap with existing exposed sources.
- Freeze the model predictions BEFORE viewing any outcomes proposed as independent evaluation. Data discovered/described during source selection are not automatically a blind reserve.
- Study has one six-symbol pseudo-family, with children's brief **unfamiliar**, not trained-long-term, recognition. Even a complete release could validate only one observer component; it cannot by itself demonstrate fully learned 36-symbol reading superiority or clear Phase186 generation gate.
- Never commit reader-level human records, access tokens or direct identifiers into this public repository. Use external approved storage and only publish appropriately de-identified, licensed aggregate evidence.
