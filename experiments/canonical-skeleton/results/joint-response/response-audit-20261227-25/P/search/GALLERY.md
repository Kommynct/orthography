# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| change 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| change 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| change 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| anchor offset | 1 | 0 / 4, 1 / 13, 2 / 10, 3 / 7 |
| restore 1 | 0 | 0 / 16, 1 / 17 |
| restore 2 | 0 | 0 / 18, 1 / 19 |
| restore 3 | 0 | 0 / 20, 1 / 21 |
| restore 4 | 0 | 0 / 22, 1 / 23 |
| check 1 | 1 | 0 / 22, 1 / 17, 0 / 20, 1 / 21 |
| check 2 | 1 | 0 / 18, 0 / 16, 1 / 23 |


Choices 0–255 use four base-four digits in slot order. Digit zero retains activation. Digits 1–3 apply the corresponding first three directions. Choices 256–279 vary the two active identities around choice 121 in slot order with tags [[4, 16, 18, 20, 22], [13, 17, 19, 21, 23], [10], [7]]. The unchanged pair is already shown in the first panel. A plus marks a complete two-position choice and a star indicates the submission. These are reduced nominal views. See the complete probe plates below.

![All 280 choices](choices.png)

## Joint decisions

* 1. Choice 85, tags (4, 5, 6, 7), single predecessor 85
* 2. Choice 101, tags (4, 9, 6, 7), single predecessor 101
* 3. Choice 121, tags (4, 13, 10, 7), single predecessor 109
* 4. Choice 256, tags (4, 17, 10, 7), active sites [0, 1]
* 5. Choice 266, tags (18, 17, 10, 7), active sites [0, 1]
* 6. Choice 271, tags (20, 17, 10, 7), active sites [0, 1]
* 7. Choice 276, tags (22, 17, 10, 7), active sites [0, 1]
* 8. Choice 276, tags (22, 17, 10, 7), two-position decision

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
