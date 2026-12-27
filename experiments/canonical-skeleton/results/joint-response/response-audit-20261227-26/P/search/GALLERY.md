# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| change 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| change 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| change 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| anchor offset | 1 | 0 / 4, 1 / 13, 2 / 10, 3 / 7 |
| reach minus | 0 | 3 / 16, 1 / 17 |
| reach plus | 0 | 3 / 18, 1 / 19 |
| branch | 0 | 3 / 20, 1 / 21 |
| join | 0 | 3 / 22, 1 / 23 |
| check 1 | 1 | 3 / 20, 1 / 17, 3 / 16, 1 / 21 |
| check 2 | 1 | 1 / 19, 3 / 18, 1 / 23 |


Choices 0–255 use four base-four digits in slot order. Digit zero retains activation. Digits 1–3 apply the corresponding first three directions. Choices 256–279 vary the two active identities around choice 121 in slot order with tags [[4], [13, 17, 19, 21, 23], [10], [7, 16, 18, 20, 22]]. The unchanged pair is already shown in the first panel. A plus marks a complete two-position choice and a star indicates the submission. These are reduced nominal views. See the complete probe plates below.

![All 280 choices](choices.png)

## Joint decisions

* 1. Choice 81, tags (4, 5, 2, 7), single predecessor 81
* 2. Choice 145, tags (8, 5, 2, 7), single predecessor 145
* 3. Choice 121, tags (4, 13, 10, 7), single predecessor 145
* 4. Choice 256, tags (4, 13, 10, 16), active sites [3, 1]
* 5. Choice 256, tags (4, 13, 10, 16), active sites [3, 1]
* 6. Choice 263, tags (4, 17, 10, 20), active sites [3, 1]
* 7. Choice 263, tags (4, 17, 10, 20), active sites [3, 1]
* 8. Choice 256, tags (4, 13, 10, 16), two-position decision

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
