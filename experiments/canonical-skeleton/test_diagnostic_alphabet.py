import unittest
import numpy as np
from diagnostic_alphabet import objective,field,N,H,W,contours
class Diagnostic(unittest.TestCase):
    def test_empty_and_gradient(self):
        self.assertTrue(np.all(field(np.full((N,H,W),-3.))<0))
        p=np.random.default_rng(2).normal(size=(N,H,W))
        loss,g=objective(p,1.2)
        for ix in ((0,8,7),(14,12,4),(35,4,9)):
            old=p[ix];p[ix]=old+1e-4;a,_=objective(p,1.2)
            p[ix]=old-1e-4;b,_=objective(p,1.2);p[ix]=old
            self.assertAlmostEqual(g[ix],(a-b)/2e-4,places=7)
    def test_contours(self):
        p=np.full((N,H,W),-3.)
        p[:,5:19,4:12]=3.
        a=contours(p)
        self.assertEqual(len(a),36)
        self.assertTrue(all(x.startswith("M") and x.endswith("Z") for x in a))
