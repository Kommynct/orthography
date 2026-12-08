# Reproducing the frozen R545 validation

Start with `R545_validation_report.md` and `INDEX.md`. Results are complete; no font build is part of reproduction.

## Delivered contents

- Original403-file validation package, unchanged, under `input/orthography_R545_validation/`.
- New executable direct-vector analysis, frozen protocols/corpora, condition-separated results, comparator audits and human-evidence registers under `audit_work/`.
- Main report, concise handoff, reviewed figures, package manifest and integrity checker.
- Existing comparator inputs with redistribution notices where available. No R545 font binary is supplied or created.

Duplicate comparator binaries are consolidated under `audit_work/inputs/fonts/`; historical receipts retain their original execution paths. The reproduction wrapper resolves the shared inputs explicitly.

The preserved archive contains historical builders and recipes. They are not called by this audit. Only stored R545 outlines and exact retained case rectangles are rendered.

## Verify without extra dependencies

From this directory:

```text
python verify_bundle.py
```

The standard-library checker verifies every manifest entry plus the independent candidate geometry/SVG digests. Success produces a short JSON result; failure exits2 with one-line stderr. It does not mutate any input.

## Rerun analysis

Runtime used: Python3.12, fontTools4.61.1, numpy2.3.5, scipy1.17.0, matplotlib3.10.8, Pillow13.0.0, HarfBuzz10.2.0, FreeType2.14.3, RAQM0.11.0. Dependencies were verified from installed APIs and official documentation. No package installation is automated. Different versions can change native pixels and must be recorded as different rendering conditions.

Full rerun additionally requires these exact external inputs. They are deliberately omitted from redistribution; numeric evidence, source provenance and images remain included.

| Input | Required location in this package | SHA256 / source |
|---|---|---|
| Nimbus Sans Narrow regular | `audit_work/inputs/fonts/NimbusSansNarrow-Regular.otf` | `0111cf7c05377c4f1685d37bfa8b3edd2033278122f69e0a9803a8514e352b99`; archived `inputs/control_manifest.json` and URW package provenance |
| SGA Regular original WOFF | `audit_work/competitors/Sga-Regular.woff` | `65bdebeb582f739ac7318b8f834d656a2fc194d4acc5792dfd13dfb632c8ccba`; immutable blob in competitor `SOURCE_PROVENANCE.json` |
| Attributed2012 Dotsies mirror | `audit_work/competitors/Dotsies_2012_mirror.ttf` | `c6dccb1de53b6e22d9cb29881921b5f780313ee21b5380b8ee77c686c9cd70bc`; immutable blob in same register |

Nimbus was an external archived control; SGA/Dotsies redistribution permissions remain unresolved. David Occhino's secondary coverage-only Aurebesh binary is also excluded under its explicit license. Its exact coverage results and source identifiers remain included. These omissions are not missing candidate geometry or missing measurements.

With verified external inputs and the declared runtime available:

```text
python reproduce.py --output recomputed
```

This writes a new analysis directory, leaving delivered results and candidate inputs untouched. It checks required inputs instead of silently skipping them. Existing SGA WOFF container decoding for HarfBuzz changes no outlines, metrics or mapping. Candidate font compilation never occurs. The rerun covers physical metrics, serif optical-size sensitivity, full62 pair/transform diagnostics and focused figures. Secondary competitor-coverage scripts can be run on the exact inputs named in their registers.

The exact per-source notices are under `audit_work/inputs/notices/` and the original archive. Elian and AurebeshAF include their creator/license evidence. No new license is asserted for third-party fonts.

`REPRODUCTION_CHECK.json` records a completed end-to-end rerun of the delivered wrapper. Full pair/transform tables, corrected topology, layout rows and selected final figures reproduced byte-for-byte; all 160 optical-size result rows also matched. This is reproducibility evidence, not another independent experiment.

## Reading the results correctly

- `physical_metrics/results/layout_rows.json`: new native-control/direct-vector layout measurements; do not relabel these as identical raster pipelines.
- `physical_metrics/results/archived_reproduction.json`: exact replay of 120 historical external native advances.
- `optical/results/all_pair_diagnostics.csv.gz`: same-vector-renderer raw optical differences. No normalized human score or probability.
- `optical/results/r545_topology.json`: corrected4-connected background hole counts;8-connected foreground. All three predeclared coverage thresholds retained.
- `optical/results/implementation_review_corrections.json`: original execution receipt, implementation repairs and final-source hashes. Metadata fixes did not require repeating unchanged pair calculations.
- `human_evidence/METHOD_REVIEW.md`: independent software review; this is not independent trained-reader evidence.
- `optical/results/final_input_integrity.json`:402 original manifest entries matched, none missing/changed.

Both median normalizations are preserved. For R545 they are numerically equal and cannot count as independent evidence. Every specimen uses the exact requested text; Dotsies explicitly marks its unavailable digit line rather than substituting fallback digits.

Readability, critical print size, fatigue and trained error distributions remain unmeasured. Neither code execution nor successful integrity checks change that verdict.
