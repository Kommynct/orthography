import unittest
import numpy as np
import measured_constructive_growth as g
import phase_performance_deep as d
import scalable_joint_search as scale

class Tests(unittest.TestCase):
    def test_activation_single_operation(self):
        for k in range(226001,226020):
            s,guide=g.activate(g.q.joint_empty()[0],k)
            self.assertFalse(s.region().is_empty)
            if guide["kind"]=="sweep_activation":
                self.assertEqual(len(s.graph.edges),1)
                self.assertTrue(s.added.is_empty and s.cut.is_empty)
                self.assertIsNotNone(g.x.regular_curve(next(iter(g.a.curves(s.graph)))[0]))
            else:
                self.assertFalse(s.graph.edges)
                self.assertFalse(s.added.is_empty)
                self.assertTrue(s.cut.is_empty)

    def test_supported_growth_actual_incidence_and_measurement(self):
        s,guide=g.activate(g.q.joint_empty()[0],226001)
        if not s.graph.edges:
            s=g.q.center(g.q.insertion(g.q.joint_empty()[0],226001,"free_path"))
        option=g.w.materialize(s,0,1,"test")
        self.assertIn("phases",option)
        child,guide=g.supported_growth(option,226033,[])
        self.assertIsNotNone(child)
        self.assertGreater(len(child.graph.edges),len(s.graph.edges))
        self.assertIn("native_anchor_distance",guide)
        measured=g.w.materialize(child,0,2,"test")
        self.assertIn("record",measured)

    def test_missing_axis_and_junction_diagnosis(self):
        option={"record":{"physical":{"bad":[],"legacy":None,"cohesion":[1,0],"generated_axis_present":False},
            "coherence":{"actual_views":{"24/raw":{"junction_pixels":2},"14/minimized":{"junction_pixels":0}},
                "axis":None,"morphology":{"opening_loss_fraction":.01,"closing_fill_fraction":.02}},
            "phase_topology":{"mismatches":1},"phase_persistence":{"14/minimized":{"worst_rms":.4,"worst_distance":1.}}}}
        diag=g.diagnosis(option)
        self.assertTrue(diag["missing_axis"] and diag["junction_loss_24raw_to_14min"])
        self.assertEqual(diag["phase_topology_mismatches"],1)

    def test_budget_and_measured_joint_feedback(self):
        with scale.inventory_size(2),d.VisiblePool(count=2,fast_dp=True) as pool,d.PackedChannels(count=2,budget=256*1024**2) as scorer:
            # Actual geometry, full transform coverage and original 8 slots.
            options,proposals,attempts,trace=g.construct(g.q.joint_empty(),226001,
                scorer.measure,lambda tasks:pool.materialize(tasks,capture_errors=True))
            self.assertEqual(sum(row["slots_per_identity"] for row in trace),g.q.BIRTH_POLLS)
            self.assertLessEqual(len(proposals),2*g.q.BIRTH_POLLS)
            self.assertEqual(len(proposals)+len(attempts),2*g.q.BIRTH_POLLS)
            self.assertTrue(all(len(block)<=g.q.BIRTH_POLLS for block in options))
            self.assertTrue(all("constructive_guide" in z["record"] for z in proposals))
            self.assertTrue(any(z["record"]["constructive_guide"].get("transaction",{}).get("joint_guidance") for z in proposals))

if __name__=="__main__":
    unittest.main()
