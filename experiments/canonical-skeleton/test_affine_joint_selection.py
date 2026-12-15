import unittest
import numpy as np
from shapely.geometry import box
from shapely import affinity

import affine_joint_selection as h
import autonomous_free_geometry as q

def audit(d,flag=False):
    rows=[{"pair":list(pair),"residual":d,"exact_control_tolerance_flag":flag,
           "witnesses":{"a_to_b":{"residual":d},"b_to_a":{"residual":d}}} for pair in q.PAIRS]
    return {"pairs":rows,"tested":6,"expected":6,"exact_flags":6 if flag else 0}

class Tests(unittest.TestCase):
    def test_tradeoff_not_false_equivalence(self):
        base={"rank":[.139],"affine":audit(.2141)}
        better={"rank":[.0667],"affine":audit(.2122)}
        duplicate={"rank":[0.],"affine":audit(1e-8,True)}
        self.assertFalse(q.affine_ok(better["affine"],base["affine"]))
        selected,front=h.actual_selection([
            {"choice":(1,0,0,0),"group":better},
            {"choice":(2,0,0,0),"group":duplicate}],base)
        self.assertEqual(selected,(1,0,0,0))
        self.assertEqual(len(front),2)
        self.assertFalse(h.valid_audit(duplicate["affine"]))

    def test_missing_affine_direction_fails(self):
        w=audit(.2)
        del w["pairs"][0]["witnesses"]["a_to_b"]
        self.assertFalse(h.valid_audit(w))
        w=audit(.2);w["pairs"][0]["witnesses"]["b_to_a"]["residual"]=1e-8
        self.assertFalse(h.valid_audit(w))

    def test_pareto_shortlist_preserves_extremes(self):
        ranked=[((.1,), (1,)),((.2,), (2,)),((.3,), (3,)),((.4,), (4,))]
        predicted=[(r,c,d) for (r,c),d in zip(ranked,(.2,.25,.21,.5))]
        choices,front=h.shortlist(ranked,predicted,budget=3)
        self.assertEqual([z[1] for z in front],[(1,),(2,),(4,)])
        self.assertIn((1,),choices);self.assertIn((4,),choices)
        self.assertEqual(len(set(choices)),3)

    def test_frozen_map_cannot_reward_translation(self):
        one=box(3.,4.,7.,9.)
        two=affinity.translate(one,xoff=4.,yoff=-2.)
        w={"matrix":np.eye(2).tolist()}
        self.assertAlmostEqual(h.frozen_distance(one,two,w),0.)
        one=affinity.translate(one,xoff=2.,yoff=5.)
        self.assertAlmostEqual(h.frozen_distance(one,two,w),0.)

    def test_signed_direction_uses_actual_overlap(self):
        z=box(9.,9.,15.,15.)
        views=[((0,1),"a_to_b",z)]
        for add in (True,False):
            point,slopes=h.patch_location(z,views,226001,add)
            self.assertIsNotNone(point)
            self.assertGreater(slopes[0],0.)
            self.assertEqual(bool(h.S.contains_xy(z,point.reshape(1,2))[0]),not add)

    def test_historical_control_only(self):
        r=h.historical_audit()
        self.assertEqual(r["old_rejects"],12)
        self.assertEqual(r["exact_gate_passes"],12)
        self.assertEqual(r["counterfactual_selected"],3)

if __name__=="__main__":
    unittest.main()
