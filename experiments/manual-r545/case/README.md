# Case-only exploration

Base inventory remains untouched. Read `REPORT.md` for six initial generic mechanisms; `WIDTH_FOLLOWING_REPORT.md` for the separately preregistered natural-width overline extension. Protocols predate their comparative renders. This directory contains no accepted case revision.

Root/SVG reproduction after copying this directory inside the manual experiment:

```text
python case_exploration/render_case.py --root . --svg baseline/R545.svg --modes frozen_overline width_following --output case_exploration/width_following_r545
python case_exploration/render_case.py --root . --svg trials/T002_i_foot.svg --modes frozen_overline width_following --output case_exploration/width_following_t002
```

Initial six mechanisms can be reproduced with `--root . --svg baseline/R545.svg --output NEW_DIRECTORY` or with `--bundle PATH/TO/R545_validation --output NEW_DIRECTORY`. Use a new output directory to preserve earlier observations. `--modes` selects experimental case construction only; active SVG is never written.

Root supplies inherited vector renderer, fonts and fontTools/matplotlib/numpy/Pillow/scipy. svgpathtools1.8.0 is additionally used for the generic attached-bar anchor. Bundled Noto Sans punctuation source and copyright notice reproduce the declared interaction fixture. All dependencies were already available and checked; no package installation or candidate font construction occurs.

`T001_INDEPENDENT_REVIEW.md` is an independent review note for root's s-waist trial; it changes no case result.
