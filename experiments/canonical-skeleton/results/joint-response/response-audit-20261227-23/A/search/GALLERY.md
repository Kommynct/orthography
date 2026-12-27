# Development views

Every rendered probe, including displaced observations and rejected choices. Columns follow the identities and measurement tags listed for each row. All simultaneous combinations reference these exact component images. See [ordered choices, paths, measurements and final selection](response.json). Triplets are 14, 18 and 24 px. See the [final submission](../GALLERY.md).

| Row | Offset | Slot / tag, left to right |
|---|---:|---|
| collective | 0 | 0 / 0, 1 / 1, 2 / 2, 3 / 3 |
| wave 1 | 0 | 0 / 4, 1 / 5, 2 / 6, 3 / 7 |
| wave 2 | 0 | 0 / 8, 1 / 9, 2 / 10, 3 / 11 |
| wave 3 | 0 | 0 / 12, 1 / 13, 2 / 14, 3 / 15 |
| wave 4 | 0 | 0 / 16, 1 / 17, 2 / 18, 3 / 19 |
| wave 5 | 0 | 0 / 20, 1 / 21, 2 / 22, 3 / 23 |
| wave 6 | 0 | 2 / 24, 0 / 25 |
| current displacement | 1 | 2 / 10, 0 / 12, 1 / 13 |
| trial displacement | 1 | 2 / 24, 0 / 25 |
| both displacements | 2 | 2 / 10, 0 / 12, 2 / 24, 0 / 25 |


Every joint option at nominal placement. Row labels give the round and zero-based choice. Stars mark the selected provisional state. Tiles reduced for display. The full component views follow.

![All choices](choices.png)
## Set decisions

The leftmost bit refers to the first site in the row. One uses the proposed change. Zero keeps that member. Columns in the final set always use slot order.

* 1. Sites [0, 1, 2, 3], choice 0011, resulting tags [0, 1, 6, 7]
* 2. Sites [0, 1, 2, 3], choice 1010, resulting tags [8, 1, 10, 7]
* 3. Sites [0, 1, 2, 3], choice 1101, resulting tags [12, 13, 10, 15]
* 4. Sites [0, 1, 2, 3], choice 0000, resulting tags [12, 13, 10, 15]
* 5. Sites [0, 1, 2, 3], choice 0000, resulting tags [12, 13, 10, 15]
* 6. Sites [2, 0], choice 00, resulting tags [12, 13, 10, 15]

![controls](controls.png)

![generated-axes](generated-axes.png)

![raw-controls](raw-controls.png)

![minimized-controls](minimized-controls.png)
