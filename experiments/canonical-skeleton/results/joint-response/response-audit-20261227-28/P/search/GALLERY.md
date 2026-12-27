# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| change 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| change 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| change 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| anchor offset | 1 | 0 / 4, 1 / 13, 2 / 10, 3 / 15 |
| reach minus | 0 | 1 / 16, 3 / 17 |
| branch | 0 | 1 / 18, 3 / 19 |
| first check | 1 | 1 / 16, 3 / 19, 1 / 18 |
| transport | 0 | 0 / 20, 1 / 21, 3 / 22, 2 / 23 |
| second check | 1 | 0 / 20, 1 / 21, 3 / 22, 2 / 23 |


Choices 0–255 use four base-four digits in slot order. Digit zero retains activation. Digits 1–3 apply the corresponding first three directions. Choices 256–263 vary the two active identities around choice 123 in slot order with tags [[4], [13, 16, 18], [10], [15, 17, 19]]. Choices 264–278 apply displacement throughout the group starting from choice 260 with tags [[4, 20], [16, 21], [10, 23], [19, 22]]. Both unchanged groups appear in the earlier panels. A plus marks a complete two-position choice and a star indicates the submission. These are reduced nominal views. See the complete probe plates below.

![All 279 choices](choices.png)

## Joint decisions

* 1. Choice 81, tags (4, 5, 2, 7), single predecessor 81
* 2. Choice 161, tags (8, 9, 2, 7), single predecessor 161
* 3. Choice 123, tags (4, 13, 10, 15), single predecessor 189
* 4. Choice 259, tags (4, 16, 10, 17), active sites [1, 3]
* 5. Choice 260, tags (4, 16, 10, 19), active sites [1, 3]
* 6. Choice 260, tags (4, 16, 10, 19), two-position decision
* 7. Choice 274, tags (20, 16, 23, 22), active sites [0, 1, 3, 2]
* 8. Choice 272, tags (20, 16, 10, 22), two-position decision

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
