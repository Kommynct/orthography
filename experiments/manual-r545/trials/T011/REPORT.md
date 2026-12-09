# T011: shorter left r serifs

## Decision

**Provisionally accept.** The two shortened left projections retain visible serif cues in the reviewed native18/24 px contexts and four14 px phases. The upright and hooked shoulder remain exact. No material new rival, repeated-symbol grouping failure or case-marker ownership failure was observed in this bounded review. The intrinsic width saving therefore has a defensible engineering basis. Human reading noninferiority remains unmeasured.

Root independently reviewed the candidate and promoted it to **R556**. `PROMOTION.json` records accepted SVG SHA-256 `481b8c47420c63a7ff26703c3722706fc880aed01c5e097c3b983ce8b5a3e0b2` and248 exact native candidate→accepted raster comparisons (all62, both layouts,18/24 px, phase(.375,.25)). Those are root's promotion checks; this reviewer did not rerun them. Publication status belongs to `records/COMMITS.json`.

Source R555 SHA-256: `c5987fc74cbefd313c1115fbda6474118a5da4d86327dcfd000225e590d147d8`.

Evaluated candidate SHA-256: `cee6460de0ca764ab04073e8f45aa4ccea6bafde3ba7a81dbd0ffbc4295a40ad`.

`PROTOCOL.md` was written before editing/rendering; its SHA-256 is `ba0ceddba8ae4d5017dfe4d9b8e7dec8e9df0bd55f214d06899c14a5c443f52c`. There was one trial magnitude and no parameter sweep. C003 case translation was not integrated.

## Exact edit and scope

Three exact path substitutions each occurred once: `M26 -37.999`→`M56 -37.999`, `H26Z`→`H56Z`, and `L36.91777 453.424`→`L66.91777 453.424`. Both serif endpoints move30 units right. Every other path command remains exact, including stem boundaries x137.22318/199.3181, the hooked shoulder and xMax374.

Equal400 placement stays origin0/advance400. Natural r/R placement changes origin0→−30 and advance400→370. The existing C001 mechanism changes only R marker x33.3263157895→63.3263157895 and width333.3473684211→303.3473684211. Marker y603 and thickness100 remain exact.

`audit.py` independently verified the three substitutions, unchanged mapping, exact other35 base paths/bounds, exact all62 y bounds, changed natural metrics only for r/R, changed case bar only R, unchanged reference600/pitch1120, and the immutable baseline hashes. Frozen R545 JSON remains `8c0e957de7dbd98cf4ecf41c3a343aca37c2fa0cee807f3cff166c9a71fd9943`; frozen SVG remains `2f7a2b34eedb9b84dfd60b557cbf8ec288e3c078bdc1beae245b4db9fad108d3`.

Slanted serif edges become shorter and steeper. Preserving their y coordinates and endpoint heights does **not** establish constant normal thickness everywhere.

## Measurements

| Quantity | R555 | T011/R556 | Interpretation |
|---|---:|---:|---|
| r ink width |348|318|−8.620690%|
| r height |566.069|566.069|Exact unchanged|
| r natural advance |400|370|−7.5%; provisional layout|
| Lower left projection |111.22318|81.22318|Right projection106.44679 remains|
| Upper left projection |100.30541|70.30541|Stem thickness62.09492 remains|
| r filled area |71181.443084|66951.488084|−5.942497%|
| R marker width |333.347368|303.347368|−8.999621% marker area|
| Balanced36 mean advance |389.634135|388.800802|−0.213876% versus parent|
| Balanced36 mean ink width |337.634135|336.800802|−0.246815% versus parent|
| Natural repeated-r projected gap |52|52|No extra side spacing|
| Equal400 repeated-r projected gap |52|82|Extra control whitespace, not a reading gain|
| Natural repeated-R marker gap |66.652632|66.652632|Same bounds-based ownership clearance|
| Full62 vertical envelope |929.7544|929.7544|No vertical saving|

Versus frozen R545, balanced mean advance is1.060308% lower (392.967468→388.800802); balanced mean ink width is1.222013% lower (340.967468→336.800802). These are equal-importance inventory measurements. They are not English frequency-weighted efficiency or equal-reading-performance results.

The required provisional pangram contains one r. Its natural advance changes12567.346725→12537.346725 units for both lowercase and uppercase; digit-row advance3830.645930 is unchanged. This mapping-dependent width consequence did not select the edit. No wrapping or line-pitch benefit is claimed.

## Actual rendering review

Twenty-four PNG pages were opened and visually inspected; exact filenames/hashes are in `REVIEW.json`. Review includes both focus pages at18/24, all36 `rcr/crc` neighbor sheets in both layouts at18/24, both focus pages at all four14 phases, native r/R sampling supplements, both balanced variable-length sheets, two strong-Latin comparison sheets, the complete alphabet chart, and the first blur14 focus page.

Generated material is broader than that visual review. The context renderer produced1770 frames; the phase/layout supplement produced64. All frame-edge ink checks were zero. The evaluator generated30240 pair rows and found no exact duplicates. The enumerated triplet schedule and all generated14-px rival sheets were **not** exhaustively inspected by a human. Pair differences and absence of exact duplicates establish neither confusion rates nor mature inventory quality.

### Retained cues and costs

- **r/t and r/i:** r retains its hooked right shoulder, upper left serif and lower bar. The t top bar and i single lower foot remain distinct in ordinary-size contexts. Shortening does not remove r's upper shoulder or turn it into a single plain upright.
- **r/p, r/b and r/f:** p retains its high arch/long right downstroke; b retains its lower enclosed bowl; f retains its differently directed upper curve and sloping lower return. The r shoulder stays open below. No new closed or near-closed r bowl appeared in the inspected scenes.
- **r/1, r/4 and other35 relations:** the stem-plus-serifs pattern remains distinct from1's lower bulb and4's enclosed upper structure. All36 primary context sheets did not reveal a new material rival, including l/n/j/z/a/y/c/k/g/u/v/w/x/0/2/3/5/6/7/8/9/e/h/m/q/s/d. This is a qualitative engineering judgment, not an experimentally measured confusion matrix.
- **Repeated r/R:** lower foot becomes visibly right-biased. Repeated strokes are closer under natural advances, as intended, but left serif cues and intervening channels remain visible. C001 R markers stay individually associated in the reviewed repeats, mixed case and identifiers. Nine percent less marker area remains a real signal cost; unchanged gaps do not prove unchanged case recognition.
- **Natural raster placement:** origin−30 moves unchanged stem/shoulder geometry−0.7 px at14,−0.9 px at18 and−1.2 px at24. Apparent stem weight changes by phase. The fixed-origin equal control isolates the local outline change; actual natural rendering includes that phase change and shifted downstream placements. Neither condition was recentered or chosen as the sole acceptance condition.

At four14-px phases, both left cues remained visible; no complete serif disappearance or gross marker fusion was observed. Blur14 and stress10 continue to suppress fine shape differences. They did not supply the reason to accept.

## Unfavorable diagnostics preserved

Raw equal-layout clear18 absolute coverage differences decrease for r/t81.023529→77.219604, r/b93.929413→90.305878, r/1 66.400002→62.666664, r/4 99.180389→98.364700 and r/z96.470589→92.674507. r/i decreases81.603920→81.572556. In natural layout, origin/sampling changes accompany larger decreases for r/b93.929413→78.596085 and r/1 70.274506→55.372547; r/f also decreases79.854904→76.827454. All35 r-pair clear18 values for both layouts are preserved in `REVIEW.json`; all conditions remain in the compressed evaluator CSV.

These are unvalidated image differences. Removing ink can lower them without removing the diagnostic structure a reader uses; moving a declared origin also changes them substantially. Increases elsewhere are not used as recognition gains. The actual r/b and r/1 comparisons were inspected and remained qualitatively differentiated, while their human tradeoff remains unresolved.

Natural blur14 threshold.75 foreground components worsen2→3; equal layout remains2. Under stress10, natural threshold.5 changes2→1, while threshold.75 yields0 for both versions. Neither result is a human recognition or counter-visibility outcome. Clear18/24 and four14 phases remain one foreground component at the three recorded thresholds, but this also does not demonstrate reading quality. Clear coverage falls approximately5.80–5.98%, consistent with less ink plus sampling effects.

## Evidence and competitor interpretation

The hypothesis reuses `protocol/EVIDENCE.md`: inventory-relative distinctiveness and feature ownership justify preserving whole-form cues and checking both neighbor orders; nonmonotonic spacing and peripheral-width findings caution against equating a narrower bound with better reading. Earlier endpoint reductions are engineering precedent only. No fresh human data, reserve access or new observer model enters this decision.

Nimbus Sans Narrow, Roboto Condensed and Source Serif4 opsz20 were rendered at equal median-base36 height. Their distinct capital forms and different width/weight distributions remain relevant controls. The condensed Latin rows remain strong width references; this small edit does not establish superiority over them. Equal body-height normalization does not establish equally usable physical reading size or reading performance.

## Stopping assessment

No further concrete base-geometry edit is supported by this scoped review. The r result supports this30-unit reduction, not another reduction: upper left projection is now70.30541 against62.09492 stem thickness, lower bar already right-biased, and further shortening would consume surviving serif signal. Remaining width in enclosed and branched forms serves counters, bends, prongs or direction cues; blanket narrowing would be a new hypothesis requiring specific evidence.

Earlier concerns still matter: h/o and w/x orientation relationships, m/0 and0/5 shared enclosure motifs, l/0 and4/5 peripheral distinctions, p/q and n/7 contextual differentiation, and cumulative repeated-symbol grouping. Prior R553/R554 audits and the R555 h trial investigate them but do not prove human safety. The all36 r-context review supplies no new visible defect or specific remedy for these unchanged relations. Repeating deferred angular-x or adding tiny orientation tags has no new supporting observation here.

Vertical footprint remains large; case mechanisms remain provisional. Reducing all heights would alter useful height/structure cues and does not follow from this width experiment. C003 capitalization has a separate protocol/review and remains outside this decision. Visual span, sustained comfort, trained speed/accuracy/comprehension, dyslexic-reader variation and equal-performance superiority over strong Latin remain unresolved. That uncertainty prevents a maturity or success claim; it is not the sole reason to refrain from an unsupported extra edit.

## Reproduction and artifacts

`source_R555.svg` is the frozen parent; `T011_r_serifs.svg` is the evaluated editable candidate. `build.py` makes the exact edit and `geometry.json`. `render.py` creates native contextual figures and receipts. `sampling_layouts.py` produces fixed-crop phase/layout supplements without refitting. The existing evaluator was run with before=`source_R555.svg`, after=`T011_r_serifs.svg`, changed=`r`, output=`trials/T011/evaluation`. `audit.py` verifies source/geometry scope and summarizes already-generated diagnostics without new raster tests. Parent controls accepted geometry and publication.

![Complete candidate alphabet rendered from evaluated SVG](evaluation/complete_alphabet.png)
