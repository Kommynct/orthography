import unittest
import numpy as np
import skeleton_first as s

class SkeletonFirst(unittest.TestCase):
    def test_fresh_graphs_and_joint_descriptor(self):
        rng=np.random.default_rng(s.SEED)
        graphs=[s.fresh(rng) for _ in range(36)]
        self.assertTrue(all(s.valid(g) for g in graphs))
        self.assertTrue(all(s.components(g)==1 for g in graphs))
        terms,loss=s.terms([s.descriptor(g) for g in graphs])
        self.assertTrue(np.isfinite(terms).all() and np.isfinite(loss))
    def test_exact_subdivision(self):
        g={"nodes":[[4.,5.],[13.,18.]],"edges":[{"a":0,"b":1,"u":[2.,-1.],"v":[-1.,2.]}]}
        old=s.curves(g)[0];s.split(g,0)
        for a,b in zip(s.curves(g)[0][-1:],s.curves(g)[1][:1]):np.testing.assert_allclose(a,b)
        self.assertEqual(s.components(g),1)
        self.assertTrue(s.valid(g))
    def test_detached_components(self):
        g={"nodes":[[4.,5.],[5.,13.],[13.,6.],[14.,16.]],"edges":[{"a":0,"b":1,"u":[0.,0.],"v":[0.,0.]},{"a":2,"b":3,"u":[0.,0.],"v":[0.,0.]}]}
        self.assertEqual(s.components(g),2)
        self.assertGreater(s.descriptor(g)[2],0)
    def test_native_stroke(self):
        orig=s.g.glyph
        try:
            s.g.glyph=s.glyph
            a=s.g.masks(["M4,5C6,8 10,16 13,19"]*36,s.g.LABELS,12)
            self.assertTrue(np.all(a.sum((1,2))>0))
        finally:s.g.glyph=orig
    def test_pins(self):
        self.assertEqual(len(s.verify()),30)

if __name__=="__main__":unittest.main()
