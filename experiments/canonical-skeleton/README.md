# Canonical skeleton and joint design

[Live checkpoint](../../PROJECT_STATE.md) · [Active roadmap](STRUCTURAL_IDENTITY_SPACE_ROADMAP.md) · [Architecture](ARCHITECTURE_REVIEW.md) · [Experiment guide](../../docs/RESEARCH.md) · [Execution](../../docs/COMPUTE.md)

Select the protocol from the checkpoint. This directory mixes reusable code with historical experiments. A protocol, request, fixture or workflow name alone carries no authority to run it.

## Implementation map

| Task | Start with |
|---|---|
| Edit one joint geometric state | [Free geometry](free_geometry_state.py), [joint core](joint_inverse_core.py), [physical checks](autonomous_free_geometry.py), [legacy](joint_axis_restoration.py) |
| Construct four from empty | [Protocol](COLLECTIVE_FOUR.md), [joint activation](collective_activation.py), [measurements](development_journal.py), [set selection](joint_poll.py), [deformations](elastic_edit.py) |
| Trace repeated collisions and joint choices | [Initial competition](joint_competition.py), [adaptive third change](accessible_branches.py), [allocation control](verify_accessible_branches.py), [pair ledger](joint_routing.py), [terminal recovery](terminal_reserve.py), [contact edits](contact_motion.py) |
| Turn attached paths in response to aligned overlap | [Protocol](PATH_TORQUE.md), [rotation](path_torque.py), [independent check](verify_path_torque.py), [physical controls](test_path_torque.py) |
| Compare alternatives on a fresh verified run | [Current groups](live_targets.py), [accounting and permutation controls](test_live_targets.py), [sharing and loss](dependence_cuts.py) |
| Locate changes required for joint compatibility | [Protocol](REPAIR_TARGETS.md), [bounded endpoint sets](repair_targets.py), [independent dense checks](verify_repair_targets.py), [exposed receipts](repair_study.py) |
| Redistribute curvature and track actual pixel reversals | [Protocol](TURN_DISTRIBUTION.md), [geometry](turn_distribution.py), [independent check](verify_turn_distribution.py), [mask evidence](turn_evidence.py) |
| Fit the signed area and verify the delivered graph | [Area control](filled_area.py), [independent radial integration](verify_filled_area.py), [pre-draw controls](test_filled_area.py) |
| Compare full precision transform batches | [Primary](visible_skeleton.py), [independent fields](witness_attribution.py), [unbatched byte controls and timings](test_plane_batches.py) |
| Count compatible alternatives and dependencies | [Whole-table reconstruction](verify_routing.py), [incidence and losses](stability_evidence.py), [minimum program removals](dependence_cuts.py), [exposed panel controls](PLACEMENT_COVERAGE.md) |
| Spend certified savings and preserve the original decision | [Protocol](LIVE_PURCHASES.md), [allocation](live_purchases.py), [independent check](verify_live_purchases.py), [full symbolic controls](test_live_purchases.py) |
| Check whether a comparison can be omitted | [Scope and decision](SHARED_PURCHASES.md), [purchase rule](shared_purchases.py), [exposed receipts](purchase_study.py), [dense check](verify_shared_purchases.py) |
| Recover complete measurements after a reporting failure | [Bound source](recovery-source.json), [verification only](sealed_recovery.py), [tamper tests](test_sealed_recovery.py) |
| Check a hosted job | [Preflight and roster](../../ci/audit_guard.py), [execution and recovery](../../docs/COMPUTE.md), [frozen test IDs](../../ci/response-audit-tests.txt) |
| Separate search from evaluation | [Filtered worker](collective_worker.py), [starts and replay](collective_starts.py), [preflight controls](test_submission_preflight.py), [transaction](collective_transaction.py), [decision verification](verify_collective_transaction.py) |
| Check an emergent topology | [Axis separation](adaptive_axes.py), [physical support](adaptive_support.py), [sampling](sampling_check.py), [restart](verify_collective_audit.py) |
| Export, extract and inspect | [Export and arrays](joint_response_controls.py), [engine](engine.py), [minimizer](skeleton_geometry.py), [intervention trace](intervention_trace.py), [support](branch_observations.py) |
| Check transforms and identity | [Region refinement](affine_region_exchange.py), [rational PL orbits](structural_identity_orbits.py), [path correspondence](structural_path_correspondence.py) |
| Score all rivals | [33 offsets and checkpoint bytes](placement_transfer.py), [directional scores](phase_robust_geometry.py), [row index and measurement](joint_response_controls.py), [independent fields](subdivision_audit.py) |
| Verify a change | [Protection rule](joint_response.py), [guards](feasibility_observations.py), [finite decisions](joint_feasibility.py), [clean restart](verify_joint_feasibility.py), [support verification](verify_branch_feasibility.py) |
| Reuse visual templates | [Group charts](joint_response_controls.py), [phases](phase_robust_geometry.py), [pair panels](joint_feasibility.py), [overlays](subdivision_audit.py), [full specimen example](results/joint-response/response-audit-20261217-12/alphabet/GALLERY.md) |
| Regression examples | [Scoring](test_joint_response.py), [repair](test_joint_repair.py), [coupling](test_joint_feasibility.py), [support](test_branch_feasibility.py), [attribution](test_collision_attribution.py) |

**Check assumptions before reuse.** `measure(..., within=True)` measures complete groups in the four-slot implementation. D4/D5 decision code expects four corners and five transitions. Their guards assume one connected body with a hole only in slot 3. These are fixture-specific assumptions. Declare the new geometry's topology and verify it independently. Preserve every general physical and legacy check. Identify any shared code in the independent audit.

## Evidence by question

| Question | Evidence |
|---|---|
| Why keep generating and visible checks separate? | [D3b repair](results/joint-response/response-audit-20261220-04/REPORT.md) · [gallery](results/joint-response/response-audit-20261220-04/GALLERY.md) |
| Why compare both sequential orders and direct changes? | [D4 factorial](results/joint-response/response-audit-20261220-05/REPORT.md) · [gallery](results/joint-response/response-audit-20261220-05/GALLERY.md) |
| Why check unchanged rivals and support? | [D5 branch and bend](results/joint-response/response-audit-20261220-06/REPORT.md) · [gallery](results/joint-response/response-audit-20261220-06/GALLERY.md) |
| Why retain every transform and the original observer? | [D6 diagnosis](results/joint-response/response-audit-20261226-01/REPORT.md) · [gallery](results/joint-response/response-audit-20261226-01/GALLERY.md) |
| Where are reading and formal evidence? | [Reading plan](DESIGN_EVIDENCE_PLAN.md) · [eligibility](EXISTING_EVIDENCE_SUFFICIENCY.md) · [exposure](../../history/DATA.md) · [formal requirements](../../ci/protocols/acceptance-v1.json) |
| Where are earlier failures and observer studies? | [Research index](../../history/INDEX.md) · [earlier experiment routes](https://github.com/Kommynct/orthography/blob/42581487b9c3093fdec410b9d91592198802d401/experiments/canonical-skeleton/README.md) · [response archives](results/joint-response) |

Read the report before opening large tables or images. Use exposed examples as evidence only. Never supply them to a new constructor.
