# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| change 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| change 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| change 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| anchor offset | 1 | 0 / 12, 1 / 5, 2 / 6, 3 / 11 |
| restore 1 | 0 | 2 / 16, 0 / 17 |
| restore 2 | 0 | 2 / 18, 0 / 19 |
| restore 3 | 0 | 2 / 20, 0 / 21 |
| restore 4 | 0 | 2 / 22, 0 / 23 |
| check 1 | 1 | 2 / 20, 0 / 17, 0 / 21, 2 / 22 |
| check 2 | 1 | 2 / 18, 0 / 19, 2 / 16 |


Choices 0–255 use four base-four digits in slot order. Digit zero retains activation. Digits 1–3 apply the corresponding first three directions. Choices 256–279 vary the two active identities around choice 214 in slot order with tags [[12, 17, 19, 21, 23], [5], [6, 16, 18, 20, 22], [11]]. The unchanged pair is already shown in the first panel. A plus marks a complete two-position choice and a star indicates the submission. These are reduced nominal views. See the complete probe plates below.

![All 280 choices](choices.png)

## Joint decisions

* 1. Choice 85, tags (4, 5, 6, 7), single predecessor 85
* 2. Choice 149, tags (8, 5, 6, 7), single predecessor 149
* 3. Choice 214, tags (12, 5, 6, 11), single predecessor 151
* 4. Choice 260, tags (17, 5, 6, 11), active sites [2, 0]
* 5. Choice 262, tags (17, 5, 18, 11), active sites [2, 0]
* 6. Choice 263, tags (17, 5, 20, 11), active sites [2, 0]
* 7. Choice 263, tags (17, 5, 20, 11), active sites [2, 0]
* 8. Choice 264, tags (17, 5, 22, 11), two-position decision

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
