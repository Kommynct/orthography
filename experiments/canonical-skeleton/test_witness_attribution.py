import unittest

import numpy as np

import witness_attribution as w


class WitnessTests(unittest.TestCase):
    def test_vectors_and_rigid_control(self):
        z = np.zeros((12,12),bool)
        z[3:8,4] = z[7,5:9] = True
        identity = [1,1,0,0]
        x,y,h = w.vectors(z,[identity,[2,2,0,0],[1,1,1,0]])
        np.testing.assert_allclose(x,y,atol=1e-12)
        np.testing.assert_allclose(h,w.vectors(z[:,::-1],[identity])[0],atol=1e-12)
        self.assertLess(h@x,1)
        self.assertAlmostEqual(x@x,1)
        with self.assertRaises(ValueError):
            w.vectors(np.zeros_like(z),[identity])

    def test_reverse(self):
        args = (1,3,1,2,1,8,7)
        self.assertEqual(w.keys(*args,True,346,0),((1,2,1,8,346),(3,1,1,7,0)))
        self.assertEqual(w.keys(*args,False,346,0),((1,2,1,8,0),(3,1,1,7,346)))

    def test_cosine_and_switch(self):
        d = np.array([[0,0],[1,-1],[0,-2.]])
        fixed,parts = w.parts(d,np.array([1,.25,0]))
        np.testing.assert_allclose(fixed,[1,0,-1])
        np.testing.assert_allclose(parts[2],[0,.25,1])
        self.assertTrue(w.decision(.9,.89).startswith("REGRESSION"))
        self.assertTrue(w.decision(.8,.89).startswith("IMPROVEMENT"))
        self.assertEqual(w.decision(.89,.89),"UNRESOLVED")

    def test_nonlinear_additivity(self):
        x = np.zeros((900,84))
        x[:,9],x[:,18],x[:,10] = .25,-.125,.6
        step = np.zeros((3,16))
        step[0,0] = 1
        y = w.linear(x,step)
        self.assertAlmostEqual(y[0,81],.1875)
        self.assertEqual(y[-1,81],0)
        self.assertAlmostEqual(y[0,10],.1875)
        np.testing.assert_allclose(w.linear(x+1,step),1+y)

    def test_error_metrics_and_fixed_maximum_coexist(self):
        record = dict(**w.breakdown(np.zeros((3,900))),axis=.83,actual=.91,fixed=.89)
        self.assertEqual(record["fixed"],.89)
        self.assertEqual(record["fixed_error"]["maximum"],0)
        self.assertEqual(record["full"]["n"],900)
