import unittest
import numpy as np

import joint_native_growth as j
import measured_constructive_growth as g
import phase_performance as p
import phase_performance_deep as d
import scalable_joint_search as scale

class Tests(unittest.TestCase):
    def test_partial_native_phase_parity(self):
        state=g.q.center(g.q.insertion(g.q.joint_empty()[0],226001,"free_path"))
        option=g.w.materialize(state,0,1,"test")
        self.assertIn("phases",option)
        measured=j.native_pair([j.region_key(state,phase) for phase in j.PHASES])
        self.assertNotIn("error",measured)
        for size in j.SIZES:
            for k in range(len(j.PHASES)):
                np.testing.assert_array_equal(measured["points"][size][k],
                    option["phases"][k]["points"][f"{size}/minimized"])
            self.assertGreaterEqual(measured["persistence"][str(size)]["rms"],0.)

    def test_actual_partial_pair_response(self):
        pts=[np.array([[0,0],[1,1],[2,1],[3,0]],float),
             np.array([[0,0],[1,0],[2,1],[3,1]],float)]
        banks=[[{"label":["new",0],"new":True,"points":{s:(z,z) for s in j.SIZES},
                 "unary":np.zeros(scale.D)}] for z in pts]
        scorer=p.Measurements(threads=0)
        factors,records=j.partial_factors(banks,scorer)
        scores,_,_,_=g.r.directional_scores(pts)
        expected=max(scores[0,1],scores[1,0])
        self.assertAlmostEqual(factors.edges[0,1][0,0,12],expected,places=6)
        for row in records[0]["channels"].values():
            np.testing.assert_allclose(row["forward"],scores[0,1],rtol=0,atol=1e-6)
            np.testing.assert_allclose(row["backward"],scores[1,0],rtol=0,atol=1e-6)

    def test_joint_selection_pins_mixed_candidates_and_fills_slots(self):
        def entry(number,pts,new,penalty=0):
            value=np.zeros(scale.D);value[0]=penalty
            return {"label":["new" if new else "old",number],"new":new,
                    "points":{s:(pts,pts) for s in j.SIZES},"unary":value}
        x=np.array([[0,0],[1,0],[2,0],[3,0]],float)
        y=np.array([[0,0],[1,0],[2,1],[2,2],[1,3],[0,2]],float)
        banks=[[entry(0,x,False),entry(1,y,True,1)],
               [entry(0,x,False),entry(1,y,True),entry(2,x,True)]]
        chosen,report=j.select_joint(banks,p.Measurements(threads=0),"balanced")
        self.assertEqual(set(chosen),{0,1})
        self.assertTrue(all(banks[i][u]["new"] for i,u in chosen.items()))
        for i,u in report["pinned_new"].items():self.assertEqual(chosen[i],u)
        self.assertEqual(len(report["partial_pair_responses"]),1)
        self.assertLessEqual(report["new_completion_combinations"],9)

    def test_full_slot_and_direction_budget(self):
        with scale.inventory_size(2),d.VisiblePool(count=2,fast_dp=True) as pool,d.PackedChannels(count=2,budget=128*1024**2) as scorer:
            options,proposals,attempts,trace=j.construct(g.q.joint_empty(),226001,
                scorer.measure,lambda tasks:pool.materialize(tasks,capture_errors=True),
                pool=pool,proposal_budget=128*1024**2)
            self.assertEqual(len(proposals)+len(attempts),2*g.q.BIRTH_POLLS)
            self.assertEqual(sum(len(row["joint_preflight_batches"]) for row in trace),g.q.BIRTH_POLLS)
            self.assertTrue(all(len(block)<=g.q.BIRTH_POLLS for block in options))
            for z in proposals:
                detail=z["record"]["constructive_guide"]["joint_preflight"]
                self.assertEqual(len(detail["directions"]),j.DIRECTIONS)
                self.assertLessEqual(detail["native_finalists"],j.FINALISTS)
                self.assertEqual(sum(row.get("chosen",False) for row in detail["directions"]),1)

if __name__=="__main__":
    unittest.main()
