import math
import unittest
import numpy as np
import constructive_information as c

class ConstructiveTests(unittest.TestCase):
    def test_empty_and_variable_radius(self):
        self.assertFalse(c.mask(c.Shape()).any())
        s=c.reachability()["variable_radius"]
        a=c.mask(s,112,97)
        self.assertEqual(c.topology(a),(1,0))
        self.assertGreater(a.sum(),0)
        self.assertLess(np.mean(abs(a-c.mask(s,112,49))),.01)

    def test_topology_and_boundary(self):
        s=c.reachability()
        for name in ("junction","closed","disconnected"):
            a=c.mask(s[name],112,97)
            self.assertGreater(a.sum(),0)
        self.assertEqual(c.topology(c.mask(s["closed"],112,97)),(1,1))
        self.assertEqual(c.topology(c.mask(s["disconnected"],112,97))[0],2)
        self.assertGreater(c.mask(s["filled"],112,97).sum(),c.mask(s["closed"],112,97).sum())
        self.assertLess(c.mask(s["signed_cut"],112,97).sum(),c.mask(s["filled"],112,97).sum())

    def test_exact_transform(self):
        p=c.bezier(81)@np.asarray(c.control_set()[0][0].sweeps[0][0])
        q=c.apply_transform(p,.43,math.log(1.7),True)+[3,5]
        r=c.registration(p,q)
        self.assertLess(min(x["rms"] for x in r.values()),.01)

    def test_duplicate_and_joint_intervention(self):
        s=c.control_set()[0]
        r=c.pair_rows([c.mask(x) for x in s])
        self.assertEqual(c.rank(r)[0],0)
        for directed in (True,False):
            _,out=c.intervention(s,18,directed,c.SEED)
            self.assertEqual(out["evaluations"],80)
            self.assertGreaterEqual(c.rank(out["trace"][-1]["rows"]),c.rank(r))

if __name__=="__main__":
    unittest.main()
