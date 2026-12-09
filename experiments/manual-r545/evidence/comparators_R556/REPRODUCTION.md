# R556 comparator reproduction

Exact accepted source `accepted/R556.svg`, SHA-256 `481b8c47420c63a7ff26703c3722706fc880aed01c5e097c3b983ce8b5a3e0b2`. `SNAPSHOT.json` records source confirmation, protocol and unchanged-tool hashes before rendering. Commands run from the manual experiment root and write only this directory. `-B` prevents shared bytecode-cache writes.

```sh
python -B tools/compare_controls.py --svg accepted/R556.svg --output evidence/comparators_R556
```

```sh
python -B evidence/comparators_R553/make_review_artifacts.py --directory evidence/comparators_R556
```

```sh
python -B evidence/comparators_R556/make_selected_panels.py
```

The first command regenerates13 states,52 metric conditions, eight full sheets, source records and260 native frame receipts. Its generated REPORT table is supplemented here with reviewed snapshot interpretation. The second unchanged postprocessor makes readable52-condition summaries, seven native-pixel crops and R550 control-receipt checks. The third uses existing `specimen_figure` for the declared seven-state18px presentation under both normalizations, records56 extra receipts, and verifies220 frozen/control receipts plus44 metric conditions against T009/R554. It also records the h/r path changes and exact dimensional differences in `relative_to_R554.json`.

`selected_controls_median26_18.png` and `selected_controls_median36_18.png` show current natural, frozen natural, Nimbus, Roboto, Liberation Sans/Serif and Source Serif4 opsz20. Full-roster outputs retain opsz8/12, equal-advance controls, DejaVu Mono and Elian. Selection changes no font geometry, scale rule or numerical result. `selected_panels.json` records source, dimensions and hashes. Saved pixel sizes describe native raster sampling; a viewer may resize their display.

Fonts remain external inputs described in [inputs/README.md](../../inputs/README.md). Exact binary hashes and Source Serif coordinates appear in `inputs.json`; no binary is copied or generated. Dotsies remains archival only. Use the existing environment, with no installs or production font creation.

`summary.json`/`summary.csv` preserve every condition's balanced means/ranges, required text advances/bounds, paragraph width,500px wrapping, maximum wrapped advance, space contribution, pitch and nominal/actual footprint. Full per-character/per-line data remain in `metrics.json`. `DATA_MANIFEST.json` preserves exact data hashes without reencoding; `render_summary.json` records full-run integrity. No active/shared geometry, prior snapshot, Git or upload action changes.
