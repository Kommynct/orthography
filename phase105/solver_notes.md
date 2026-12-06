# Phase105 native solver continuation

## Outcome

The direct-poll controller improves the nominal raster objective, but the resulting state **regresses under the independent sampling-condition audit**. It is neither feasible under the unchanged nominal policy nor qualified across sampling conditions. No alphabet generated and no threshold changed. The experiment covers four synthetic identities with fixed five-node capacity; it does not qualify a 36-identity construction method.

## Exact Phase104 continuation

`phase104/restore_joint.py` resumed its complete schema-2 checkpoint from `phase104/restored/native_checkpoint.npz`, verifying current and retained eligible states before further work. Eight additional rounds consumed 306 algorithm evaluations plus three resume-verification evaluations. Outputs remain in `phase105/native/`.

| Nominal measure | Imported round 10 | Continued round 18 |
| --- | ---: | ---: |
| Maximum positive residual | 0.014925579995630267 | 0.011339128308773594 |
| Sum of squared positive residuals | 0.00038432629441465926 | 0.0002085155307919165 |
| Positive constraints | 2 | 2 |

Only rounds 11 and 16 accepted moves, both from exact measured-probe fallback. All eight LP models predicted essentially zero maximum violation, while all 24 subsequent line-search candidates failed exact acceptance. This is evidence of poor local linear prediction for the native observer, not proof that the constraints are infeasible.

## Dense joint direct polling

`native_poll.py` imports round 18 as an explicitly new search trajectory. It constructs a complete orthogonal basis over the 79 analytically live continuous parameters using NumPy QR, then evaluates positive and negative directions as complete four-identity transactions. Each trial is evaluated against every unchanged native constraint. There is no independent glyph catalog, evolutionary population, or derivative interpolation. Working-state acceptance retains the existing lexicographic maximum/squared-violation rule; eligible states are separately retained under the original strict gate.

Eight directions form each batch. The controller accepts the best exact improvement within the batch, expands its global Euclidean step by 1.25 on improvement, halves the step after unsuccessful informative trials, and doubles it when every trial leaves measured evidence unchanged. The lower bound is 1e-6, rather than the previous 0.15 bound. The two controllers use different radius definitions, so their scalar radii should not be interpreted as equal physical displacements. The basis, cursor, generator state, step, current state, and retained state are checkpointed; checkpoints cover completed batches. The source fingerprint includes the new controller.

This is a bounded polling heuristic, not an implementation of MADS or a convergence theorem. Batches adapt before completing a full poll at one fixed point. No stationarity or global-optimum claim follows.

The initial budget was 192 native trial evaluations, using 96 signed-direction pairs across two orthogonal bases. Seven complete transactions were accepted. All four coordinate blocks changed. The final checkpoint and complete journal are in `phase105/native_poll/`.

| Nominal measure | Poll input | Poll output |
| --- | ---: | ---: |
| Maximum positive residual | 0.011339128308773594 | 0.01059958736605382 |
| Sum of squared positive residuals | 0.0002085155307919165 | 0.00011256103897579928 |
| `cluster/whole_ink/3` | 0.008940900401474439 | 0.00045802472115763493 |
| `cluster/shared_path/3` | 0.011339128308773594 | 0.01059958736605382 |

The nominal strict gate accepts the final change. That acceptance is limited to its original sampling condition and is insufficient for qualification.

## Independent rechecks and rejection

`native_witness.py` reruns native construction and the legacy observer without the evaluator cache. At 65 centerline samples, every final nominal residual reproduces exactly. Increasing to 129 centerline samples leaves the maximum and two positive family constraints unchanged, but changes four raster pixels by 0.0625 and changes another residual by 0.02328642459581509. Equal worst scores do not establish raster or observer invariance.

The root sampling audit then evaluated nine conditions, varying coverage integration density and sampling phase. Its files are `sampling/raster_stability.json` for the Phase104 state and `poll_sampling/raster_stability.json` for the direct-poll result. The maximum residual across the finite set rises from 0.1357912224976041 to 0.1468020136021122. All three positive envelope constraints worsen:

| Constraint | Phase104 envelope | Poll envelope |
| --- | ---: | ---: |
| `cluster/whole_ink/3` | 0.03673256746577569 | 0.04600379315306968 |
| `pair/shared_path/1/2` | 0.10279609166560566 | 0.10293628246518383 |
| `cluster/shared_path/3` | 0.1357912224976041 | 0.1468020136021122 |

The stricter transaction over this finite condition set rejects the apparent nominal improvement. The poll output must not be described as the best overall state or a qualified alphabet seed. These nine cases are a finite diagnostic, not a continuous robustness guarantee.

## Family witness diagnosis

The legacy family score first maximizes every pair over blur scales, then averages the resulting pair scores within a family. Its strongest nominal final whole-ink family has cohesion 0.8003664197769261, but no single blur scale gives that same family more than 0.7953954567200655. Its strongest shared-path family has pooled cohesion 0.8084796698928431 but at most 0.7917305446553714 at one scale. Both caps are 0.8.

An exhaustive check of all four triples at each blur scale finds the largest observed same-scale whole-ink cohesion 0.7953954567200655 and shared-path cohesion 0.7995448255113652. The latter belongs to a different triple, `[0,1,3]`, at scale 1.2. Thus the remaining nominal family violations arise from conservative aggregation across different viewing conditions, rather than a single simultaneously observed family above the cap. Missing observations remain explicit and are not counted as demonstrated separation.

This diagnostic does **not** justify dropping the family constraints to pass the state. Sampling-phase stress exposes an independently violated pair and worse family envelopes. Any coherent-family redesign must preserve that independent rejection and be validated on the rejected/control fixtures. `native_poll_witness.json` retains all pair/scale witnesses and exhaustive same-scale maxima.

## Regression evidence and next implementation target

`native_poll_test.py` verifies exact interrupted/uninterrupted native trajectories, including parameters, both residual dictionaries, retained states, RNG, basis, cursor, radius, serialized history, and evaluation counts. The basis spans 79 live dimensions with orthogonality error 8.88e-16 in the regression. Every basis direction supports all four identities. A null-response case leaves geometry state uncommitted and expands the step. Tests do not imply convergence or reading fluency.

The next solver must include the finite-condition envelope during proposal evaluation and acceptance, retaining the underlying per-condition witnesses. Merely finding a lower nominal score, changing the family aggregation, or continuing the same local search would not address the demonstrated regression. Native graph growth, filled-region search, a validated structural observer, and production-scale construction remain separate unfinished requirements.

## Entrypoint and qualification boundary

The supported Phase105 command entrypoint is `python phase105/run.py SCRIPT.py [arguments]`, executed with the verified project runtime. For example, `python phase105/run.py native_poll.py --resume phase105/native_poll/native_checkpoint.npz --output phase105/native_poll --budget 192` resumes a nominal search experiment. `python phase105/run.py sampling_guard.py` runs the separate finite-condition comparison. The launcher preserves audit stdout and nonzero child exit status, while presenting argparse, import, and runtime failures as one concise stderr line. It accepts only Python script basenames resolving inside Phase105 and cannot invoke itself. The numerical solver source remains unchanged and its checkpoint fingerprints remain valid.

`sampling_guard.py` is an **external audit**, not an integrated poll acceptance test. The current runner does not call it while proposing or saving nominal iterates. No production promoter or alphabet exporter exists in Phase104/105, and solver/witness reports explicitly keep `release_qualified` false. The guard's `candidate_may_replace_baseline` field concerns the experimental baseline under its finite protocol; it is not a production qualification flag. This handoff does not claim an integrated production path. Any future promotion path must verify the exact candidate checkpoint digest and require the relevant independent guards before changing qualification state.
