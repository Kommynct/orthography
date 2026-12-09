# T006 — angular lower return of x

**Recommendation: DEFER.** Preserve the candidate as an evaluated experiment; retain the accepted x. The proposed corner changes a small local part of the silhouette, but the inspected comfortable-size evidence does not establish a useful improvement in the w/x relationship. No conspicuous new collision or rival was observed. This is insufficient evidence for promotion, not a demonstrated recognition failure.

Parent: `accepted/R550.svg`, SHA-256 `c6e6e2e6ddecb9ab64bb234f07aa49cc804e65e01a6f1f545275db4febabb831`. Assignment branch head: `dfb6b1665b6871bddebb9e1b309a39636ce6ba53`. Candidate: [T006_x_angular_return.svg](T006_x_angular_return.svg), SHA-256 `b814d28e22304aa7b8d7ff2e07a5264060569adcf1be47a900ec76dd07e90b7c`. This trial makes no active/accepted mutation or Git commit. The root reviewer owns adoption.

## Hypothesis and exact edit

[PROTOCOL.md](PROTOCOL.md) was written before editing or comparative results. Rounded double-shoulder w and x's lower return contribute to a family resemblance under 180-degree rotation. Their ordinary upright forms already differ in their dominant stroke and terminals. They are not established human-confusion pairs.

Only the two quadratic boundaries of x's lower return were replaced. Each became two straight segments through the original arc's exact y-minimum. New inner vertex: `(286.958469831, 101.000493878)`; outer vertex: `(296.620269666, 2.90259000495)`. Original endpoints and all other path segments remain. Both edges changed as one bend property. This preserves bounds, but does not preserve every local stroke section.

Archived [perceptual evidence](../../protocol/EVIDENCE.md) motivates a substantial structural cue and review against the entire alphabet. Wiley & Rapp's expertise findings, Coates/Bernard/Chung's neighboring-feature findings, and the orientation literature do not establish that angularity itself is better, or predict R545 human confusion. No additional literature or independent reserves were accessed.

## Measured consequences

Exact values and rendered receipts: [metrics.json](metrics.json).

| Measurement | R550 | T006 | Consequence |
|---|---:|---:|---|
| x ink width | 334.626565427 units | Same | No width saving |
| x height | 600 units | Same | No vertical saving |
| x natural advance | 386.626565427 units | Same | No spacing-derived advantage |
| Balanced36 mean natural advance | 391.300801542 units | Same | Neutral inventory efficiency unchanged |
| Filled x area | 58,821.157833 units² | 58,227.068589 units² | −1.009992% |
| Lower-return horizontal ink section at y=10 | 44.100569 units | 18.593259 units | −57.838958% near the new tip |
| Full62 vertical envelope | −41.7544 to 888 units | Same | Pitch and occupied envelope unchanged |

The y=10 section is a horizontal slice close to the outer vertex, not a perpendicular stroke-width estimate. Its reduction documents the new tip's concentrated signal; it does not demonstrate a broken stroke. At y=120 the opposite inner-edge change increases the corresponding horizontal section by approximately4.80 units. Local weight redistribution therefore exceeds the small net-area change.

Native clear x coverage falls0.3945–0.9765% across the two layout modes and six clear conditions. Coverage is a rendering diagnostic, not a recognition score. All35 unchanged base paths, case bars, mapping, advances, origins and pitch match R550. All560 unchanged-base native comparisons match byte for byte. All698 recorded sequence frames have zero boundary ink. All11 PNGs passed a final Pillow decode check.

The frozen R545 x is geometrically and raster-identical to R550 x in the tested conditions. Whole-inventory R545 comparisons retain previously accepted s/i/g/t and case differences; those differences are not credited to T006. Required specimen advances and conditional wrapping inputs are identical between R550 and T006 because every advance is unchanged.

## Inspection and disposition

Reviewed both complete36 rival sheets at18 and24 px, targeted neighbors and repeats, four native14 px phases, mixed variable-length sequences, orientation probes, enlarged native sampling and the complete candidate chart. Equal400 and natural conditions keep the frozen600-unit scale and declared origins; neither layout is selected to favor the candidate.

- At24 px the lower return is slightly more angular. At18 px its change is weak. The dominant w/x relationship persists in [orientation.png](orientation.png), which uses the same fixed rotation center for every state.
- [contexts_18.png](contexts_18.png) and [contexts_24.png](contexts_24.png) show no convincing gain in repeat segmentation or feature ownership. k/g/u/v/p and the angular n/7/j family show no conspicuous new dominant rival, but absence of an obvious regression does not establish an improvement.
- In [phases_14.png](phases_14.png) and [sampling_x.png](sampling_x.png), the point remains a small sampled difference. No gross break was observed. Secondary blur diminishes this already slight distinction; no acceptance decision depends on stress10.
- [balanced_mixed.png](balanced_mixed.png) exposes ordinary directional texture without demonstrating a useful separation gain. Natural and equal layouts support the same conclusion. The complete chart includes the required specimen and strong Latin references; T006 supplies no new comparative performance evidence.

The predeclared main risk materialized: angularity functions as a weak local detail, with no measured compactness benefit or persuasive comfortable-size discrimination gain. Defer this candidate. The broader w/x relationship remains investigated and unresolved, rather than certified safe. No second candidate or parameter sweep was run.

![Complete T006 candidate inventory, including equal/natural required specimens and uppercase examples](complete_candidate_alphabet.png)

## Reproduce

From the manual experiment root, using the existing documented environment and external comparator inputs:

```sh
python trials/T006/build_and_review.py
```

The command rebuilds only T006 candidate geometry, measurements and figures. During a label-only rerender, a reader opened contexts24 while it was being written and received a decode error. The completed file and all other PNGs subsequently decoded successfully; no geometric or measurement revision followed inspection.
