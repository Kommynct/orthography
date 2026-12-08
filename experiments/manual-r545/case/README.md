# Case-only exploration and accepted construction

Read [REPORT.md](REPORT.md) for six initial generic mechanisms and [WIDTH_FOLLOWING_REPORT.md](WIDTH_FOLLOWING_REPORT.md) for the separately preregistered natural-width extension. Protocols predate their comparative renders and preserve their original exploratory status. The generic width-following overline was subsequently accepted provisionally as **C001/R547**; [records/C001.md](../records/C001.md) records that decision. Current accepted inventories retain that construction, with capitals referencing their base paths. Case exploration itself does not change base geometry or assignments.

## Reproduce from the manual experiment root

Restore exact external font inputs using [inputs/README.md](../inputs/README.md). Run commands from the directory containing `tools/`, `baseline/`, `trials/` and `case/`. Use new output directories to preserve historical observations:

```bash
python case/render_case.py --root . --svg baseline/R545.svg --modes frozen_overline width_following --output case/replay_r545
```

```bash
python case/render_case.py --root . --svg trials/T002_i_foot.svg --modes frozen_overline width_following --output case/replay_t002
```

Initial six mechanisms on the frozen base inventory:

```bash
python case/render_case.py --root . --svg baseline/R545.svg --output case/replay_six_mechanisms
```

Current accepted width-following construction on R550:

```bash
python case/render_case.py --root . --svg accepted/R550.svg --modes width_following --output case/replay_r550
```

`--modes` selects case constructions inside the rendering fixture; it never writes the source SVG. `frozen_overline` uses the bars already stored in the selected SVG, so selecting R550 does not restore the legacy R545 bars. Use the frozen R545 or isolated T002 input for the historical legacy-versus-following comparison.

Legacy archive reproduction remains available through `--bundle PATH/TO/R545_validation --output NEW_DIRECTORY`; do not combine `--bundle` with `--root` or `--svg`. Existing output directories can be overwritten by the renderer, so choose a fresh name for each replay.

## Inputs and historical records

The inherited vector renderer and recorded Python runtime use fontTools, matplotlib, numpy, Pillow and scipy; the case script additionally imports `svgpathtools` 1.8.0 for the attached-bar anchor. These dependencies were already available during development. No installation or candidate font construction is part of reproduction.

Noto Sans punctuation is an external exact-hash input. Restore `audit_work/inputs/fonts/NotoSans-Regular.ttf` from the supplied archive to `inputs/fonts/NotoSans-Regular.ttf`, SHA-256 `89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d`. The script falls back to `case/inputs/fonts/NotoSans-Regular.ttf` only when the root copy is absent. Its copyright notice remains in `case/inputs/notices/`. Automatic approval review rejected its binary Git upload; source/hash reconstruction replaces redistribution here. [inputs/README.md](../inputs/README.md) records all comparator locations and verification instructions.

`MANIFEST.json` is a preserved **development artifact manifest**, identifying the case exploration package at its original handoff. It is not a current-tree integrity manifest: subsequent README/path changes and externalization of font inputs are intentional. Historical protocols, reports, results and that manifest remain unchanged; statements describing original packaging or pre-adoption status retain their historical meaning.

`T001_INDEPENDENT_REVIEW.md` independently reviews the earlier `s`-waist trial; it changes no case result.
