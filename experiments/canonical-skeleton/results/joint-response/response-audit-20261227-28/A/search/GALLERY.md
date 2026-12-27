# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| change 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| change 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| change 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| anchor offset | 1 | 0 / 12, 1 / 13, 2 / 6, 3 / 11 |
| reach minus | 0 | 0 / 16, 1 / 17 |
| branch | 0 | 0 / 18, 1 / 19 |
| first check | 1 | 0 / 16, 1 / 19, 0 / 18 |
| transport | 0 | 2 / 20, 0 / 21, 1 / 22, 3 / 23 |
| second check | 1 | 2 / 20, 0 / 21, 1 / 22, 3 / 23 |


Choices 0–255 use four base-four digits in slot order. Digit zero retains activation. Digits 1–3 apply the corresponding first three directions. Choices 256–263 vary the two active identities around choice 246 in slot order with tags [[12, 16, 18], [13, 17, 19], [6], [11]]. Choices 264–278 apply displacement throughout the group starting from choice 260 with tags [[16, 21], [19, 22], [6, 20], [11, 23]]. Both unchanged groups appear in the earlier panels. A plus marks a complete two-position choice and a star indicates the submission. These are reduced nominal views. See the complete probe plates below.

![All 279 choices](choices.png)

## Joint decisions

* 1. Choice 84, tags (4, 5, 6, 3), single predecessor 84
* 2. Choice 152, tags (8, 5, 10, 3), single predecessor 152
* 3. Choice 246, tags (12, 13, 6, 11), single predecessor 219
* 4. Choice 259, tags (16, 17, 6, 11), active sites [0, 1]
* 5. Choice 260, tags (16, 19, 6, 11), active sites [0, 1]
* 6. Choice 260, tags (16, 19, 6, 11), two-position decision
* 7. Choice 270, tags (16, 22, 20, 23), active sites [2, 0, 1, 3]
* 8. Choice 269, tags (16, 22, 20, 11), two-position decision

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
