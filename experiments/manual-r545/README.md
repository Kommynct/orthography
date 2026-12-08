# R545 manual SVG refinement

User-authorized separate manual experiment. Current accepted inventory: **R550**, reinforced s waists, shortened i foot and t top bar, wider g lower counter and width-following generic overlines. Automated Phase186 state and acceptance rules unchanged. Work only on manual/r545-refinement-2026-12-08.

**Edit:** active/inventory.svg. **Route:** records/INDEX.md. **Frozen method:** protocol/INITIAL.md. **Evidence:** baseline/validation_R545_validation_report.md and baseline/HUMAN_EVIDENCE.md.

All36 neutral labels preserve their existing mapping. Natural widths and equal-advance controls coexist; no final spacing, assignment search, punctuation redesign or candidate font construction. Manual improvements remain provisional without trained-reader evidence.

Runtime: Python3.12; installed fontTools4.61.1, matplotlib3.10.8, numpy2.3.5, scipy1.17.0, Pillow13.0.0. Existing HarfBuzz via ctypes; no new package installation. The inherited direct-vector renderer is tools/vector_fixture.py. Input fonts are existing comparator binaries, not generated fonts. Nimbus is externally pinned and excluded from Git redistribution; set up exact file inputs/fonts/NimbusSansNarrow-Regular.otf (SHA256 0111cf7c05377c4f1685d37bfa8b3edd2033278122f69e0a9803a8514e352b99).

Reproduce from this directory with `python tools/svg_inventory.py verify` and `python tools/svg_inventory.py chart`. Conversion is baseline creation only, never rerun over accepted geometry. The SVG contains each base path once; capitals reference base paths. Frozen JSON and original SVG are provenance snapshots only.
