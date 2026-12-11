"""Synthetic negative controls for the isolated structural and reading proxies."""
import copy
import json
import unittest
from unittest import mock
from xml.etree import ElementTree as ET

import numpy as np

import engine
import human_evidence
import perceptual_analysis as pa
import reading_objectives as reading
import vector_proposals

C=json.loads((engine.HERE/"config.json").read_text())


def segment(y0=24, x0=12, y1=24, x1=48):
    from skimage.draw import line
    mask=np.zeros((64,64),dtype=bool)
    rr,cc=line(y0,x0,y1,x1)
    mask[rr,cc]=True
    return mask


class StructuralCorrespondenceTests(unittest.TestCase):
    def test_identical_skeleton_has_full_similarity_and_no_difference(self):
        a=segment()
        b,alignment=pa.align(a,a,C)
        self.assertEqual(alignment["aligned_similarity"],1.)
        report=pa.compare_skeletons(a,a,C)
        self.assertEqual(report["distinguishing_fraction"],0)
        self.assertEqual(report["topology_a"],report["topology_b"])

    def test_macro_geometry_change_survives_registration(self):
        a=segment(y0=32,x0=14,y1=32,x1=49)
        b=segment(y0=14,x0=31,y1=49,x1=31)
        report=pa.compare_skeletons(a,b,C)
        self.assertEqual(report["topology_a"],[1,0])
        self.assertEqual(report["topology_b"],[1,0])
        # D4 invariance correctly matches a vertical stroke to horizontal.
        self.assertLess(report["distinguishing_fraction"],.10)
        b=segment(y0=12,y1=12,x0=12,x1=49)
        b[12:46,49]=True
        contrast=pa.compare_skeletons(a,b,C)
        self.assertGreater(contrast["distinguishing_fraction"],.10)

    def test_junction_and_endpoint_structure_is_reported(self):
        a=segment()
        a[11:25,30]=True
        b=segment()
        self.assertGreaterEqual(len(pa.landmarks(a)["junctions"]),1)
        structural=pa.compare_skeletons(a,b,C)
        self.assertGreater(structural["endpoints"]["unmatched"],0)

    def test_pair_report_all_scales_and_no_identity_override(self):
        a=segment()
        b=segment(15,15,45,45)
        signatures={"a":{"masks":[a]*3},"f":{"masks":[b]*3}}
        report=pa.inventory_pairs(signatures,{"af":.9},C,count=1)
        self.assertEqual(len(report["pairs"][0]["scales"]),3)
        self.assertEqual(report["pairs"][0]["pair"],"af")
        self.assertFalse(report["human_validated"])

    def test_guidance_comes_from_overlapping_geometry(self):
        a=segment()
        raster=np.zeros((138,75),dtype=np.float32)
        raster[48:88,12:65]=1.
        guide=pa.repulsion_guidance(a,a,raster,C)
        self.assertEqual(len(guide["directions_svg"]),4)
        self.assertTrue(all(np.isfinite(c) for c in guide["point_svg"]))
        self.assertLess(np.dot(guide["directions_svg"][0],
                               guide["directions_svg"][1]),-.99)


class DirectedGeometryTests(unittest.TestCase):
    def test_guided_deformation_only_changes_existing_path_coordinates(self):
        path=ET.Element(engine.Q("g"))
        ET.SubElement(path,engine.Q("path"),{
            "d":"M100 100 L200 100 L200 200 L100 200 Z",
            "fill":"#111111"})
        original=copy.deepcopy(path)
        guide={"point_svg":[100,100],
               "directions_svg":[[1,0],[-1,0],[0,1],[0,-1]]}
        changes=vector_proposals.guided_deform(path,guide,C,0)
        self.assertGreater(changes,0)
        before=vector_proposals.parse_path(original[0].get("d"))
        after=vector_proposals.parse_path(path[0].get("d"))
        self.assertEqual([op for op,_ in before],[op for op,_ in after])
        self.assertNotEqual(before,after)
        self.assertEqual(path[0].get("fill"),original[0].get("fill"))

    def test_backtracking_does_not_bypass_failed_source_validation(self):
        source=ET.Element(engine.Q("g"))
        ET.SubElement(source,engine.Q("path"),{
            "d":"M100 100 L200 100 L200 200 L100 200 Z"})
        guidance={"point_svg":[100,100],
                  "directions_svg":[[1,0],[-1,0],[0,1],[0,-1]]}
        good={"min_direct_overlap":1.0,"max_native_pixel_change":0.0}
        with mock.patch.object(engine,"validate_contour_shape",
                side_effect=[engine.InvalidGeometry("deliberate first rejection"),good,good]):
            with mock.patch.object(engine,"validate_ink_bounds"):
                candidate,preservation,fraction,moved=engine.bounded_guided_contour(
                    source,source,guidance,C,0)
        self.assertEqual(fraction,.5)
        self.assertGreater(moved,0)
        self.assertEqual(preservation,good)
        self.assertNotEqual(ET.tostring(candidate),ET.tostring(source))

    def test_reverse_direction_reverses_local_motion(self):
        original=ET.Element(engine.Q("g"))
        ET.SubElement(original,engine.Q("path"),{
            "d":"M100 100 L200 100 L200 200 L100 200 Z"})
        guide={"point_svg":[100,100],
               "directions_svg":[[1,0],[-1,0],[0,1],[0,-1]]}
        positive=copy.deepcopy(original)
        negative=copy.deepcopy(original)
        vector_proposals.guided_deform(positive,guide,C,0)
        vector_proposals.guided_deform(negative,guide,C,1)
        x1=vector_proposals.parse_path(positive[0].get("d"))[0][1][0]
        x2=vector_proposals.parse_path(negative[0].get("d"))[0][1][0]
        self.assertGreater(x1,100)
        self.assertLess(x2,100)

    def test_compensation_selects_rejected_hard_collision_not_largest_delta(self):
        before={"iz":.90,"bz":.80,"uz":.72}
        after={"iz":.88,"bz":.805,"uz":.76}
        selected=engine.select_blocking_collision(
            "z","iz",before,after,None,None,None,None,C)
        self.assertEqual(selected,"bz")

    def test_compensation_prioritizes_native_hard_collision(self):
        before={"iz":.90,"bz":.70,"uz":.72}
        after={"iz":.88,"bz":.705,"uz":.77}
        old_native={"iz":.8,"bz":.92,"uz":.3}
        new_native={"iz":.8,"bz":.96,"uz":.3}
        selected=engine.select_blocking_collision(
            "z","iz",before,after,None,None,old_native,new_native,C)
        self.assertEqual(selected,"bz")

    def test_native_collision_is_blocker_even_when_composite_is_unchanged(self):
        before={"iz":.90,"bz":.705}
        after={"iz":.88,"bz":.705}
        native_before={"iz":.90,"bz":.95}
        native_after={"iz":.90,"bz":.97}
        selected=engine.select_blocking_collision(
            "z","iz",before,after,None,None,native_before,native_after,C)
        self.assertEqual(selected,"bz")

    def test_compensation_abstains_on_locked_hard_rival(self):
        before={"t1":.76,"tx":.71}
        after={"t1":.78,"tx":.73}
        selected=engine.select_blocking_collision(
            "t","tf",before,after,None,None,None,None,C)
        self.assertIsNone(selected)

    def test_coupled_repairs_never_edit_locked_rival(self):
        result=engine.compensate_collision(
            None,None,"t","tf",0,None,None,None,None,
            {"t1":.71},{"t1":.83},None,None,None,None,None,C)
        self.assertIsNone(result)

    def test_coupled_repairs_require_real_global_regression(self):
        result=engine.compensate_collision(
            None,None,"t","tf",0,None,None,None,None,
            {"tx":.80},{"tx":.79},None,None,None,None,None,C)
        self.assertIsNone(result)

    def test_coupled_transaction_uses_same_native_collision_gate(self):
        before={"ab":.85,"ac":.76}
        after={"ab":.80,"ac":.76}
        before_structural={"ab":.85,"ac":.76}
        after_structural={"ab":.80,"ac":.76}
        before_native={"ab":.80,"ac":.92}
        after_native={"ab":.80,"ac":.96}
        _,assessment,channels=engine.screen_candidate_transaction(
            before,after,before_structural,after_structural,
            before_native,after_native,C,"ab")
        self.assertFalse(assessment["accepted"])
        self.assertEqual(channels["native"],["ac"])

    def test_joint_optimization_cannot_exceed_explicit_evaluation_cap(self):
        import tempfile
        from pathlib import Path
        old=engine.load_svg(engine.HERE/'baseline'/'T021_G6_approved_123.svg.gz')
        with tempfile.TemporaryDirectory() as directory:
            report=engine.run(old,C,None,17,2,2,Path(directory))
        trials=[record["trial"] for record in report["attempts"]
                if "trial" in record]
        self.assertLessEqual(max(trials,default=-1),1)
        self.assertLessEqual(len(set(trials)),2)
        self.assertLessEqual(report["accepted_glyph_changes"],2)

    def test_risk_energy_protects_whole_inventory(self):
        old={"ab":.91,"ac":.715,"bc":.31}
        new={"ab":.90,"ac":.82,"bc":.31}
        result=engine.assess_transaction(old,new,C)
        self.assertFalse(result["accepted"])
        self.assertLess(result["risk_energy_reduction"],0)


class SequenceAndValidationTests(unittest.TestCase):
    def test_exact_mapping_requires_complete_bijection(self):
        pairs={a+b:.1 for i,a in enumerate(reading.CHARS)
               for b in reading.CHARS[i+1:]}
        initial=reading.mapping_cost(pairs,"quick 0123456789")
        self.assertEqual(initial,0.)
        mapped={c:c for c in reading.CHARS}
        mapped["a"]="b"
        with self.assertRaisesRegex(ValueError,"permutation"):
            reading.mapping_cost(pairs,"aab",mapped)

    def test_target_risk_depends_on_mapping_and_actual_input_text(self):
        pairs={a+b:.05 for i,a in enumerate(reading.CHARS)
               for b in reading.CHARS[i+1:]}
        pairs["ab"]=.96
        identity=reading.mapping_cost(pairs,"aaaa b")
        swapped={c:c for c in reading.CHARS}
        swapped["b"],swapped["z"]=swapped["z"],swapped["b"]
        self.assertLess(reading.mapping_cost(pairs,"aaaa b",swapped),identity)

    def test_exhaustive_trigram_comparison_covers_digit_contexts(self):
        one=np.zeros((16,10),dtype=np.float32)
        two=np.zeros_like(one)
        one[4:12,4]=1.
        two[4:12,7]=1.
        rasters={c:one for c in reading.CHARS}
        rasters["b"]=two
        observer=reading.ExhaustiveTrigramContrast(rasters,.85)
        result=observer.compare("a","b")
        self.assertEqual(result["evaluated_trigrams"],36*36)
        self.assertTrue(result["shared_neighbor_difference_invariant"])
        self.assertLessEqual(result["raw_shared_ink_cosine_max_not_confusability"],1.)
        self.assertGreaterEqual(result["raw_shared_ink_cosine_max_not_confusability"],
                                result["raw_shared_ink_cosine_mean_not_confusability"])
        # Same neighbors cancel exactly, regardless of amount of surrounding ink.
        baseline=observer.center[0]-observer.center[1]
        for left,right in ((0,1),(35,35),(5,19)):
            image_a=observer.left[left]+observer.center[0]+observer.right[right]
            image_b=observer.left[left]+observer.center[1]+observer.right[right]
            np.testing.assert_allclose(image_a-image_b,baseline,rtol=1e-5,atol=1e-6)
        self.assertAlmostEqual(result["optical_difference_l2"],
                               float(np.linalg.norm(baseline)),places=6)
        self.assertEqual(result["crowding_prediction"][:11],"unavailable")

    def test_crowded_similarity_resolves_changed_center(self):
        a=np.zeros((20,12),dtype=float)
        a[4:16,4]=1.
        b=np.zeros_like(a)
        b[4:16,9]=1.
        self.assertAlmostEqual(reading.crowded_pair(a,a,a,a),1.,places=7)
        self.assertLess(reading.crowded_pair(a,b,a,a),1.)
        _,contexts=reading.text_contexts("a7a 777")
        self.assertTrue(any(center=="7" for _,center,_,_ in contexts))

    def test_wrong_identity_nll_is_conditioned_on_actual_errors(self):
        probabilities={"a":.8,"b":.1,"c":.06,"d":.04}
        dev=[{"family":"development","reader":"r0","target":"a",
              "chosen":"a","predicted":probabilities}]
        held=[{"family":"new","reader":"r1","target":"a",
               "chosen":"b","predicted":probabilities},
              {"family":"new","reader":"r1","target":"a",
               "chosen":"a","predicted":probabilities}]
        report=human_evidence.wrong_identity_report(dev,held)
        self.assertEqual(report["wrong_choices"],1)
        self.assertAlmostEqual(report["conditional_wrong_identity_logloss"],
                               -np.log(.1/.2),places=6)
        self.assertAlmostEqual(report["observed_wrong_rate"],.5)
        self.assertAlmostEqual(report["predicted_wrong_rate"],.2)
        self.assertAlmostEqual(report["absolute_wrong_risk_error"],.3)
        self.assertIsNone(report["worst_pair_recall_at_k"])
        self.assertEqual(report["ranking_sparsity_warning"],
                         "Fewer observed wrong-identity pairs than requested top_k")
        self.assertIsNone(report["tail_separated_at_marginal_95"])
        top_one=human_evidence.wrong_identity_report(dev,held,top_k=1)
        self.assertEqual(top_one["worst_pair_recall_at_k"],1.)
        self.assertEqual(report["actual_wrong_pair_counts"][0]["opportunities"],2)
        self.assertFalse(report["human_validated"])

    def test_sparse_errors_cannot_fake_perfect_top_ten_recall(self):
        dev=[{"family":"dev","reader":"rd","target":"a","chosen":"a",
              "predicted":{"a":.6,"b":.2,"c":.2}}]
        held=[{"family":"held","reader":"rh","target":"a","chosen":"b",
               "predicted":{"a":.6,"b":.2,"c":.2}}]
        result=human_evidence.wrong_identity_report(dev,held,top_k=10)
        self.assertEqual(result["observed_nonzero_ranked_pairs"],1)
        self.assertIsNone(result["worst_pair_recall_at_k"])
        self.assertIsNone(result["tail_separated_at_marginal_95"])
        self.assertFalse(result["human_validated"])

    def test_uniform_baseline_is_explicit_and_untuned(self):
        probs={"a":.6,"b":.3,"c":.1}
        dev=[{"family":"dev","reader":"rd","target":"a","chosen":"a",
              "predicted":probs}]
        held=[{"family":"held","reader":"rh","target":"a","chosen":"b",
               "predicted":probs}]
        report=human_evidence.wrong_identity_report(dev,held)
        self.assertAlmostEqual(report["uniform_full_choice_logloss"],np.log(3),places=6)
        self.assertAlmostEqual(report["uniform_conditional_wrong_identity_logloss"],
                               np.log(2),places=6)
        self.assertAlmostEqual(report["conditional_wrong_identity_logloss"],
                               -np.log(.3/.4),places=6)
        self.assertAlmostEqual(report["conditional_wrong_logloss_gain_vs_uniform"],
                               np.log(2)+np.log(.3/.4),places=6)
        self.assertFalse(report["human_validated"])

    def test_no_actual_wrong_choices_stays_unscored_not_zero_loss(self):
        probabilities={"a":.9,"b":.07,"c":.03}
        dev=[{"family":"dev","reader":"r0","target":"a","chosen":"a",
              "predicted":probabilities}]
        held=[{"family":"held","reader":"r1","target":"a","chosen":"a",
               "predicted":probabilities}]
        report=human_evidence.wrong_identity_report(dev,held)
        self.assertIsNone(report["conditional_wrong_identity_logloss"])
        self.assertIsNone(report["worst_pair_recall_at_k"])

    def test_two_alternative_forced_choice_is_not_multiclass_evidence(self):
        dev=[{"family":"dev","reader":"r0","target":"a",
              "chosen":"a","predicted":{"a":.8,"b":.2}}]
        held=[{"family":"held","reader":"r1","target":"a",
               "chosen":"b","predicted":{"a":.8,"b":.2}}]
        with self.assertRaisesRegex(ValueError,"multiclass"):
            human_evidence.wrong_identity_report(dev,held)

    def test_external_benchmark_supports_independent_26_choice_families(self):
        latin={c:1/26 for c in "abcdefghijklmnopqrstuvwxyz"}
        braille={c:1/26 for c in "abcdefghijklmnopqrstuvwxyz"}
        dev=[{"family":"latin","reader":"r0","target":"a",
              "chosen":"a","predicted":latin}]
        held=[{"family":"braille","reader":"r1","target":"a",
               "chosen":"b","predicted":braille}]
        report=human_evidence.wrong_identity_report(dev,held)
        self.assertEqual(report["choice_set_sizes"]["braille"],26)
        self.assertEqual(report["actual_wrong_pair_counts"][0]["family"],"braille")

    def test_reused_trial_design_is_valid_across_readers_only(self):
        first={"family":"old","reader":"r0","target":"a","chosen":"a",
               "predicted":{"a":.7,"b":.2,"c":.1},"trial_id":"t1"}
        held={"family":"new","reader":"r1","target":"a","chosen":"b",
              "predicted":{"a":.7,"b":.2,"c":.1},"trial_id":"t1"}
        human_evidence.validate_unseen([first],[held])
        with self.assertRaisesRegex(ValueError,"duplicate reader/trial"):
            human_evidence.validate_unseen(
                [first],[held,dict(held,chosen="c")])
        human_evidence.validate_unseen(
            [first],[held,dict(held,reader="r2")])

    def test_variable_offered_rivals_use_their_own_opportunity_counts(self):
        dev=[{"family":"dev","reader":"dev-reader","target":"a","chosen":"a",
              "predicted":{"a":.5,"b":.25,"c":.25}}]
        held=[{"family":"new","reader":"r1","target":"a","chosen":"b",
               "predicted":{"a":.7,"b":.2,"c":.1}},
              {"family":"new","reader":"r2","target":"a","chosen":"a",
               "predicted":{"a":.7,"c":.2,"d":.1}},
              {"family":"new","reader":"r3","target":"a","chosen":"a",
               "predicted":{"a":.7,"c":.2,"d":.1}}]
        result=human_evidence.wrong_identity_report(dev,held,top_k=4)
        observed=result["actual_wrong_pair_counts"][0]
        self.assertEqual(observed["chosen"],"b")
        self.assertEqual(observed["count"],1)
        self.assertEqual(observed["opportunities"],1)
        self.assertEqual(observed["observed_risk"],1.0)
        self.assertEqual(result["ranked_pair_count"],3)
        self.assertEqual(result["choice_set_sizes"]["new"],3)
        limited=human_evidence.wrong_identity_report(
            dev,held,top_k=4,min_pair_opportunities=2)
        self.assertEqual(limited["ranked_pair_count"],2)
        self.assertIsNone(limited["worst_pair_recall_at_k"])

    def test_abstention_is_not_mislabeled_as_wrong_identity(self):
        probs={"a":.55,"b":.15,"c":.10,"unsure":.20}
        dev=[{"family":"dev","reader":"old","target":"a","chosen":"a",
              "predicted":probs,"non_identity_choices":["unsure"]}]
        held=[{"family":"new","reader":"r1","target":"a","chosen":"unsure",
               "predicted":probs,"non_identity_choices":["unsure"]},
              {"family":"new","reader":"r2","target":"a","chosen":"b",
               "predicted":probs,"non_identity_choices":["unsure"]}]
        result=human_evidence.wrong_identity_report(dev,held)
        self.assertEqual(result["wrong_choices"],1)
        self.assertEqual(result["abstentions"],1)
        self.assertAlmostEqual(result["predicted_wrong_rate"],.25)
        self.assertAlmostEqual(result["predicted_abstention_rate"],.2)
        self.assertAlmostEqual(result["observed_abstention_rate"],.5)
        self.assertEqual(result["actual_wrong_pair_counts"][0]["opportunities"],2)
        with self.assertRaisesRegex(ValueError,"nonidentity"):
            human_evidence.validate_unseen(
                dev,[dict(held[0],non_identity_choices=["a","unsure"])])

    def test_wilson_interval_tracks_opportunity_uncertainty(self):
        lower1,upper1=human_evidence._wilson_bounds(1,2)
        lower2,upper2=human_evidence._wilson_bounds(50,100)
        self.assertLess(upper2-lower2,upper1-lower1)
        self.assertEqual(human_evidence._wilson_bounds(0,10)[0],0)
        with self.assertRaisesRegex(ValueError,"opportunities"):
            human_evidence._wilson_bounds(2,1)

    def test_independent_human_trial_validator_is_conservative(self):
        probs={c:0. for c in human_evidence.CHARS}
        probs["a"]=.9
        probs["b"]=.1
        before={"family":"dev","reader":"r0","target":"a",
                "chosen":"a","predicted":probs}
        after={"family":"held","reader":"r1","target":"a",
               "chosen":"b","predicted":probs}
        score=human_evidence.wrong_identity_report([before],[after])
        self.assertFalse(score["human_validated"])
        self.assertEqual(score["wrong_choices"],1)
        with self.assertRaisesRegex(ValueError,"shares development"):
            human_evidence.wrong_identity_report([before],[dict(after,family="dev")])


if __name__=="__main__":
    unittest.main()
