# R545 manual SVG refinement

User-authorized separate manual experiment. Latest published geometry remains R551 at head01afec061; R552–R554 publication is blocked pending explicit approval. Current locally accepted inventory: **R554**, reinforced s waists, shortened i foot and t top bar, wider g lower counter, shorter z arms, joined8 shaft/cup, extended7 upperterminal, shorter p foot and width-following generic overlines. Automated Phase186 state and acceptance rules unchanged. Work only on manual/r545-refinement-2026-12-08.

**Result:** [REPORT.md](REPORT.md). **Edit:** [active/inventory.svg](active/inventory.svg). **Route:** [records/INDEX.md](records/INDEX.md). **Frozen method:** [protocol/INITIAL.md](protocol/INITIAL.md). **Checks:** [records/R554_REVIEW.md](records/R554_REVIEW.md). **Remote state:** [records/PUBLICATION_STATUS.md](records/PUBLICATION_STATUS.md). Baseline independent validation and human-evidence reviews remain under baseline/.

All36 neutral labels preserve their existing mapping. Natural widths and equal-advance controls coexist; no final spacing, assignment search, punctuation redesign or candidate font construction. Manual improvements remain provisional without trained-reader evidence.

Final additional case trial [C002](records/C002.md) isolates80-unit overline thickness and is deferred. 100-unit bars remain accepted. Its limited ink-envelope saving did not justify reduced marker signal in current conditions.

Runtime: Python3.12; installed fontTools4.61.1, matplotlib3.10.8, numpy2.3.5, scipy1.17.0, Pillow13.0.0; case attachment fixture also uses svgpathtools1.8.0. Existing HarfBuzz via ctypes; no package installation. Inherited direct-vector renderer: tools/vector_fixture.py. All existing comparator/label font binaries remain external exact-hash inputs; [inputs/README.md](inputs/README.md) gives archive paths and verification. No candidate font was created.

Reproduce from this directory with `python tools/svg_inventory.py verify` and `python tools/svg_inventory.py chart`. Conversion is baseline creation only, never rerun over accepted geometry. The SVG contains each base path once; capitals reference base paths. Frozen JSON and original SVG are provenance snapshots only.

Current comparison snapshot: [trials/T009/comparators/REPORT.md](trials/T009/comparators/REPORT.md), geometry identical to R554. Reproduction instructions preserve the original T009 labels. Fresh comparisons: `python tools/compare_controls.py --svg active/inventory.svg`. Historical R550 summary: `python tools/summary_figure.py` (do not overwrite current continuation figures). Per-step cumulative evaluation: `python tools/evaluate.py accepted/R549.svg accepted/R550.svg --changed t --output trials/replay_R550`. Replays overwrite their named output; choose fresh directories for new observations. Case replays and historical output manifests are explained in [case/README.md](case/README.md).

Git retains selected reviewed figures, complete protocols, numeric results and rendering sources. Additional generated pages named in review notes can be reconstructed from those sources; a generated-page manifest does not imply every image is stored in Git or every possible context was visually reviewed. [Delivery notes](records/DELIVERY.md) record publication integrity and exclusions.
