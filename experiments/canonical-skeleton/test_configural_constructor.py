import unittest
import numpy as np
import configural_constructor as x
import constructive_information as c

class Tests(unittest.TestCase):
    def test_exact_combined_both_directions(self):
        r=x.transform_controls()
        for k in ("translate","uniform","axis","rotate","reflect","combined"):
            self.assertLess(max(v["rms"] for v in r[k].values()),1e-4,k)
        self.assertGreater(min(v["rms"] for v in r["different"].values()),.01)

    def test_split_exact(self):
        p,r=c.control_set()[0][0].sweeps[0]
        l,h=x.split_cubic(p,.37)
        t=np.linspace(0,1,33)
        B=lambda t:np.stack(((1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3),axis=1)
        np.testing.assert_allclose(B(t)@l,B(t*.37)@p,atol=1e-12)
        np.testing.assert_allclose(B(t)@h,B(.37+.63*t)@p,atol=1e-12)
        s=x.branch(c.control_set()[0][0],0,.37,[5,0],1.)
        self.assertEqual(len(s.sweeps),3)
        self.assertEqual(c.topology(c.mask(s,112,97))[0],1)

    def test_shared_endpoints(self):
        s=c.control_set()[1][0]
        s=x.bend(s,[0,1],1,2.)
        np.testing.assert_array_equal(s.sweeps[0][0][-1],s.sweeps[1][0][0])

    def test_actual_visible_duplicate(self):
        s=c.control_set()[0][0]
        a=x.describe(s,18,c.quality(c.mask(s,112,97)))
        self.assertIsNotNone(a)
        r=x.rows([a,a])
        self.assertLess(max(r[0]["clean"]),1e-5)
        self.assertLess(max(r[0]["attenuated"]),1e-5)
        self.assertEqual(len(a["mdl"]),3)

if __name__=="__main__":
    unittest.main()
