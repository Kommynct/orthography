import unittest
import numpy as np

import terminal_coverage as t


class CoverageTests(unittest.TestCase):
    def test_bystander_and_protection(self):
        x = np.array([[.90,.74],[.95,.49]])
        y = np.array([[.73,.74],[.95,.49]])
        d = t.metrics(x,y,[True,False])
        self.assertTrue(d["protected"])
        self.assertFalse(d["group_protected"])
        y[0,1] += 1.e-8
        self.assertEqual(t.metrics(x,y,[True,False])["broken"],1)
        self.assertFalse(t.metrics(x,y,[True,False])["protected"])
        self.assertFalse(t.metrics(x,x,slice(None))["peak_better"])

    def test_joint_only(self):
        def table(x):
            return np.array([[.90 if x[0]==0 else .63,.90 if x[1]==0 else .74]])
        j = t.joint([0,0],{0:1,1:1},table)
        self.assertEqual(j["counts"],dict(nonempty=3,protected=1,passes=1,minimum_width=2))
        self.assertEqual(j["best"]["repaired"],2)

    def test_guidance_directions(self):
        z = dict(status="compared",guidance=[dict(clearance=.2,gain=-.01),dict(clearance=0.,gain=0.)])
        self.assertEqual(t.summary([z])["guide_counts"],{"+-":1,"00":1})
