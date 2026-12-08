# Lossless numerical records

Git publishes metrics.json.gz and metrics_initial_invalid_layout.json.gz. Decompression restores the exact corresponding JSON bytes; PACKAGING.json records both digests and sizes. build_and_review.py regenerates expanded metrics.json and corrected figures. The initial invalid-layout metrics and PNG remain labeled and excluded from adjudication. No measurement is changed by compression.
