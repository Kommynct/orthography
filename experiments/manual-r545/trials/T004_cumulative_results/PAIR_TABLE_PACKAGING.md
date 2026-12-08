# Exact pair-table publication

The renderer produces all_pairs.csv.gz. Git may publish the smaller all_pairs.csv.xz instead; both decompress to the exact same CSV bytes, columns and30,240 data rows. PAIR_TABLE_PACKAGING.json pins original gzip, expanded CSV and xz hashes. This is lossless publication only; no measurement or unfavorable condition changes. The original local gzip remains retained. Python standard-library lzma.open reads the xz directly; replaying tools/evaluate.py regenerates the usual gzip output.
