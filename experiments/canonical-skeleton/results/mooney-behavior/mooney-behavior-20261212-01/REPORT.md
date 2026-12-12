# Frozen Mooney subjective recognition results

## Completed frozen evaluation

Run [49019257303](https://github.com/Kommynct/orthography/actions/runs/49019257303), archive 6b629f248e35f5a1737a2e9e6ed7e1c7a0a06550, results blob 56afe690c73a4a532b004838fedd695eee81b6f2, results SHA256 11a22f3ee4947821b1a15f6f05fcb6912ccb640ebca89cae95d902fc874c4a8d. All 11 tests passed. All four prediction files and their SHA256s confirmed against runner logs. DEVELOPMENT_EXPOSED; all 11240 complete triplets retired for future tuning/evaluation, 91 incomplete recorded rows preserved separately. No missing recognition fields in complete triplets. Counts pre/post: 00=1539, 01=4514, 10=306, 11=4881. Gray: 1393 nonrecognition, 9847 recognition. Subjective recognition, not identity accuracy. Lead local DINOv2 improves over optical, condition-only and DreamSim on joint/improvement likelihood, but fails global DINOv2 comparator and strict marginal bias/tail noninferiority. Joint NLL 1.072736 vs global 1.067421; improvement NLL .666672 vs .663123; maximum supported concept improvement error .510318 vs .502026. The concept-cluster full-NLL interval for lead minus global crosses zero, while reader-cluster full and both gain intervals favor global. All bias noninferiority conjunctions fail. No developmental admission or independent qualification. Verbal labels and protected outcomes untouched. No post hoc model selection, no reuse of evaluation folds. HOBJ binary source-only design next.

| Model | Joint NLL | Improvement event NLL | Max concept gain error | Gain bias |
|---|---:|---:|---:|---:|
| condition_prior | 1.103317 | 0.674544 | 0.537341 | 0.000233 |
| optical_global_cosine | 1.104499 | 0.674127 | 0.538930 | 0.000109 |
| optical_registered_mean | 1.102956 | 0.674101 | 0.531276 | 0.000240 |
| optical_local_symmetric_mean | 1.103292 | 0.674290 | 0.532259 | 0.000383 |
| dinov2_global_cosine | 1.067421 | 0.663123 | 0.502026 | 0.000605 |
| dinov2_registered_mean | 1.075652 | 0.667222 | 0.507568 | 0.000477 |
| dinov2_local_symmetric_mean | 1.072736 | 0.666672 | 0.510318 | 0.000573 |
| dreamsim_global_cosine | 1.094859 | 0.673440 | 0.530606 | 0.000651 |
| dreamsim_registered_mean | 1.098183 | 0.674407 | 0.533573 | 0.000072 |
| dreamsim_local_symmetric_mean | 1.097212 | 0.674095 | 0.534374 | 0.000110 |

## Interpretation

Matched local structural features add a limited image-conditioned signal compared with the condition prior, but are not superior to the global representation on this task. Gray-pair compatibility is an oracle for pre-exposure, not evidence that readers had seen the exemplar. Reader tokens are not certified distinct humans. No claim about directed identity errors, learned unfamiliar glyphs, or cross-family qualification. No tuning, synthesis, or acceptance changes.
