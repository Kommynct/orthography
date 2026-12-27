# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| change 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| change 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| change 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| anchor offset | 1 | 0 / 12, 1 / 9, 2 / 6, 3 / 7 |
| reach minus | 0 | 0 / 16, 3 / 17 |
| reach plus | 0 | 0 / 18, 3 / 19 |
| branch | 0 | 0 / 20, 3 / 21 |
| join | 0 | 0 / 22, 3 / 23 |
| check 1 | 1 | 0 / 16, 3 / 21, 0 / 20, 3 / 19 |
| check 2 | 1 | 3 / 17, 0 / 18, 3 / 23 |


Choices 0–255 use four base-four digits in slot order. Digit zero retains activation. Digits 1–3 apply the corresponding first three directions. Choices 256–279 vary the two active identities around choice 229 in slot order with tags [[12, 16, 18, 20, 22], [9], [6], [7, 17, 19, 21, 23]]. The unchanged pair is already shown in the first panel. A plus marks a complete two-position choice and a star indicates the submission. These are reduced nominal views. See the complete probe plates below.

![All 280 choices](choices.png)

## Joint decisions

* 1. Choice 21, tags (0, 5, 6, 7), single predecessor 21
* 2. Choice 37, tags (0, 9, 6, 7), single predecessor 37
* 3. Choice 229, tags (12, 9, 6, 7), single predecessor 229
* 4. Choice 260, tags (16, 9, 6, 7), active sites [0, 3]
* 5. Choice 262, tags (16, 9, 6, 19), active sites [0, 3]
* 6. Choice 263, tags (16, 9, 6, 21), active sites [0, 3]
* 7. Choice 263, tags (16, 9, 6, 21), active sites [0, 3]
* 8. Choice 263, tags (16, 9, 6, 21), two-position decision

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
