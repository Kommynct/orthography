# Final publication integrity correction

Root independently compared all175 published files at branch head22a3eafd3d57f5b4e28e2cde657bb7c9fc7ff620 against original local bytes.174 matched. One baseline import file, baseline/active/R545_mapping.csv, had its37 CRLF line endings normalized to LF during UTF-8 text publication. Its CSV field values and all36 mappings were unchanged.

This corrective commit restores the exact4376-byte original via a binary-safe Git blob. Original SHA-256: `25e4acad7d0ab295d41c2a01b6d481f2bd6a3ebf2ae68dd6edfa5e0b9e16af0e`. Exact Git blob: `eeeb946acc698617bf862c0f71454274dcf3abcb`. The normalized4339-byte predecessor was `ad6a7ad561d51bfa7fc5098bbcb5feb550f341f6`; replacing CRLF with LF in the original reproduces that blob exactly.

Authoritative R545 JSON remained byte-identical throughout, SHA-256 `8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943`. Active R550 SVG remains `c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831`. No geometry, character assignment, rendered comparison, measurement or acceptance decision changes. This is restoration of provenance bytes, not a new glyph revision.

The same audit verified main atcd9f14c4d7f1f1371c076b123a016b03b70f11a7 and showed its142 root entries unchanged; the manual branch adds only experiments/manual-r545/. Subsequent publication uses verified Git object hashes and a leased branch update.
