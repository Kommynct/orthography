# R545 manual SVG refinement

Current accepted inventory: **R556**. Only [active/inventory.svg](active/inventory.svg) is the editable authority; [accepted/R556.svg](accepted/R556.svg) is its immutable snapshot. Separate branch: `manual/r545-refinement-2026-12-08`. Publication receipts and exact commit IDs: [records/COMMITS.json](records/COMMITS.json), [publication status](records/PUBLICATION_STATUS.md). Historical reports retain their status at the time they were written.

Read [current result](REPORT.md), [development index](records/INDEX.md), then the relevant trial. Latest changes: [h enclosure, R555](records/T010.md) and [r serifs, R556](records/T011.md). [Lower overlines, C003](records/C003.md) deferred. [Cumulative review](records/R556_REVIEW.md), [exact audit](records/R556_AUDIT.json), [all36 dimensions](records/R556_dimensions.csv), [strong controls](evidence/comparators_R556/REPORT.md).

![Current accepted alphabet](figures/R556_alphabet.png)

Eleven accepted steps improve specific structures or remove bounded width. They remain provisional engineering changes. Balanced natural mean advance is1.060308% below R545; trained-human reading superiority and equal-usability compactness remain unresolved. Every identity retains equal importance and original mapping. No new concrete edit is currently supported by reviewed evidence; this is not a maturity claim.

Keep frozen R545, automated research state, independent reserves and acceptance criteria untouched. No assignment optimization, English-frequency weighting, final typography, punctuation redesign, production font or monospace variant. Equal400 and natural width+52 are separate provisional rendering conditions.

Runtime already verified: Python3.12, fontTools4.61.1, matplotlib3.10.8, numpy2.3.5, scipy1.17.0, Pillow13.0.0, svgpathtools1.8.0 and existing HarfBuzz via ctypes. No dependency installation. Exact external font inputs and licenses: [inputs/README.md](inputs/README.md).

Reproduce current alphabet: `python tools/svg_inventory.py chart --svg accepted/R556.svg --output figures/R556_alphabet.png`. Latest before/after: `python tools/latest_changes.py --svg accepted/R556.svg --output figures/R555_R556_changes.png`. Full comparator replay: [REPRODUCTION.md](evidence/comparators_R556/REPRODUCTION.md). Choose fresh output directories for new evaluations; supplied commands overwrite named outputs. Baseline conversion is provenance work and must never overwrite accepted geometry.

Git retains protocols, evaluated SVGs, full diagnostic tables, source hashes, reviewed figures and reproduction tools. Some generated pages are reconstructible rather than stored; manifests distinguish generation from visual inspection. [Delivery notes](records/DELIVERY.md) describe external-input exclusions. No candidate font was created.
