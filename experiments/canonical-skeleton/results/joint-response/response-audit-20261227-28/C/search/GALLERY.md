# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| change 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| change 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| change 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| anchor offset | 1 | 0 / 12, 1 / 9, 2 / 6, 3 / 3 |
| reach minus | 0 | 0 / 16, 3 / 17 |
| branch | 0 | 0 / 18, 3 / 19 |
| first check | 1 | 0 / 18, 3 / 17, 0 / 16 |
| transport | 0 | 2 / 20, 0 / 21, 1 / 22, 3 / 23 |
| second check | 1 | 2 / 20, 0 / 21, 1 / 22, 3 / 23 |


Choices 0–255 use four base-four digits in slot order. Digit zero retains activation. Digits 1–3 apply the corresponding first three directions. Choices 256–263 vary the two active identities around choice 228 in slot order with tags [[12, 16, 18], [9], [6], [3, 17, 19]]. Choices 264–278 apply displacement throughout the group starting from choice 262 with tags [[18, 21], [9, 22], [6, 20], [17, 23]]. Both unchanged groups appear in the earlier panels. A plus marks a complete two-position choice and a star indicates the submission. These are reduced nominal views. See the complete probe plates below.

![All 279 choices](choices.png)

## Joint decisions

* 1. Choice 84, tags (4, 5, 6, 3), single predecessor 84
* 2. Choice 164, tags (8, 9, 6, 3), single predecessor 164
* 3. Choice 228, tags (12, 9, 6, 3), single predecessor 228
* 4. Choice 258, tags (16, 9, 6, 3), active sites [0, 3]
* 5. Choice 262, tags (18, 9, 6, 17), active sites [0, 3]
* 6. Choice 262, tags (18, 9, 6, 17), two-position decision
* 7. Choice 273, tags (21, 9, 20, 17), active sites [2, 0, 1, 3]
* 8. Choice 265, tags (18, 9, 20, 17), two-position decision

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
