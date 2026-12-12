# Wyllie temporal recognition — frozen comparison results

**DEVELOPMENT EXPOSED; all leads rejected; not independent qualification.** [Public CPU run 48951984139](https://github.com/Kommynct/orthography/actions/runs/48951984139); freeze 8778133216acadd9fcead3a7189d52b949a7a7e1; request b0a70c42d168f8c97adcd42dc7765cfd4a4d4f6f; archive cc647c344a2c7038a92261afe555a9c9339bfb45; temporal.json blob 532a4f279b1018540f13a7f40b0ffe0323459719. See [protocol](../../../WYLLIE_TEMPORAL_PROTOCOL.md) and [source report](../../../WYLLIE_SOURCE_REPORT.md). No model/threshold change after freeze.

| Exp | Reader groups | Test | Correct | Post | Other | Folds | Supported directed pairs >=10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 40 | 3860 | 2606 | 991 | 263 | 50 | 229 |
| 2 | 20 | 3600 | 2044 | 1096 | 460 | 50 | 219 |
| 3 | 20 | 3200 | 2088 | 1112 | N/A | 45 | 190 |

All 10660 retained trial responses interpreted (6738 correct, 3922 wrong; 3199 post, 723 pooled other). All retained trials predicted once. Response projection also decoded practice response cells, excluded from analysis; entire workbook response projection is development-exposed. No raw response/reader records or protected data exported. No identity-specific outcome intercepts, no presumed cross-experiment reader disjointness. No omission or offer invention. E1/E2 other foil IDs unknown; E3 genuine binary choices. Zero target/post repeats and zero cue matches to target/post in retained evaluation, even though E2 stream contains other repeated identities. E1 native-language proxy not pure unfamiliarity; E2/E3 script confounding. Source image proxies not verified physical/deployed render.

| Exp | Model | Full NLL | Wrong NLL | Abs error bias | Max condition error | Max pair error | Severe recall |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | base | .804485 | .536367 | .001627 | .123576 | .528435 | .086957 |
| 1 | joint | .806173 | .545263 | .001592 | .090572 | .529938 | .086957 |
| 1 | binding | .806268 | .545173 | .001682 | .088789 | .530033 | .086957 |
| 1 | **binding_geometry** | .807562 | .544393 | .005370 | .092317 | .533523 | .086957 |
| 1 | shuffled_binding_geometry | .807241 | .545906 | .004183 | .084651 | .530576 | .043478 |
| 2 | base | .979796 | .666979 | .001048 | .241430 | .429373 | 0 |
| 2 | joint | .969208 | .663839 | .001567 | .141779 | .439598 | .181818 |
| 2 | binding | .968003 | .662281 | .001498 | .141560 | .434208 | .227273 |
| 2 | **binding_geometry** | .969921 | .663544 | .006607 | .148121 | .457619 | .181818 |
| 2 | shuffled_binding_geometry | .969038 | .662554 | .001432 | .141420 | .413158 | .227273 |
| 3 | base | .662803 | N/A | .009330 | .100797 | .649779 | .105263 |
| 3 | joint | .670915 | N/A | .011136 | .047854 | .659859 | .157895 |
| 3 | **joint_geometry** | .664107 | N/A | .001457 | .039441 | .722232 | .105263 |
| 3 | shuffled_geometry | .675070 | N/A | .012075 | .047263 | .652448 | .210526 |

All eight primary lead comparisons fail; full NLL delta CIs all span zero. All 13 secondary comparisons fail. E2 joint vs shuffled familiarity full NLL delta CI [-.017261,-.001406] but wrong-role CI spans zero, max pair worsens .434870→.439598. E2 distractor alone lowers max condition error .241430→.152740, but mean delta CI spans zero and max pair worsens. E3 geometry reduces aggregate and condition error relative to joint but worst pair worsens to .722232 and severe recall falls. No numerical transfer or causal identification of temporal states, no geometry admission, no independent held-family proof. Do not tune these folds or promote an aggregate-calibrated model. Unresolved independent source-disjoint wrong-identity witness and learned human-aligned geometry remain blockers. Acceptance, protected reserves, original observer/prescore and synthesis pause unchanged.
