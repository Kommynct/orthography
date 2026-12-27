# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| change 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| change 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| change 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| anchor offset | 1 | 0 / 8, 1 / 5, 2 / 14, 3 / 7 |
| reach minus | 0 | 1 / 16, 2 / 17 |
| reach plus | 0 | 1 / 18, 2 / 19 |
| branch | 0 | 1 / 20, 2 / 21 |
| join | 0 | 1 / 22, 2 / 23 |
| check 1 | 1 | 1 / 20, 2 / 17, 1 / 16, 2 / 21 |
| check 2 | 1 | 2 / 19, 1 / 18, 1 / 22 |


Choices 0–255 use four base-four digits in slot order. Digit zero retains activation. Digits 1–3 apply the corresponding first three directions. Choices 256–279 vary the two active identities around choice 157 in slot order with tags [[8], [5, 16, 18, 20, 22], [14, 17, 19, 21, 23], [7]]. The unchanged pair is already shown in the first panel. A plus marks a complete two-position choice and a star indicates the submission. These are reduced nominal views. See the complete probe plates below.

![All 280 choices](choices.png)

## Joint decisions

* 1. Choice 84, tags (4, 5, 6, 3), single predecessor 84
* 2. Choice 88, tags (4, 5, 10, 3), single predecessor 88
* 3. Choice 157, tags (8, 5, 14, 7), single predecessor 88
* 4. Choice 157, tags (8, 5, 14, 7), active sites [1, 2]
* 5. Choice 157, tags (8, 5, 14, 7), active sites [1, 2]
* 6. Choice 270, tags (8, 20, 14, 7), active sites [1, 2]
* 7. Choice 270, tags (8, 20, 14, 7), active sites [1, 2]
* 8. Choice 270, tags (8, 20, 14, 7), two-position decision

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
