import unittest
import numpy as np
import visible_skeleton as v
import skeleton_first as s
import robust_joint as g
import engine

class VisibleSkeleton(unittest.TestCase):
    def test_transformed_point_cloud(self):
        self.assertEqual(len(v.VISIBLE),80)
        points=np.array([[0.,0.],[2.,0.],[4.,0.],[4.,2.],[4.,4.],[2.,5.]])
        for grid in [[(1.6,1.6,False,0)],[(1.,1.,True,0)],[(1.,1.,False,90)],[(.75,1.,True,135)]]:
            moved=points@v.transform_matrices(grid)[0].T+[9.,17.]
            # Forward coverage is exact for the frozen grid. General
            # rotate-then-inverse-scale is not closed under axis scaling
            # followed by rotation; all real pair checks use both directions.
            q=v.point_vectors(moved,[(1.,1.,False,0)])[0]
            self.assertGreater(float((v.point_vectors(points,v.VISIBLE)@q).max()),.98)

    def test_gate_no_regression(self):
        self.assertFalse(v.better({"violations":1,"objective":0.},{"violations":0,"objective":1.}))
        self.assertTrue(v.better({"violations":0,"objective":1.},{"violations":1,"objective":0.}))

    def test_actual_visible_extraction(self):
        graph={"nodes":[[4.,5.],[13.,18.],[6.,20.]],"edges":[
           {"a":0,"b":1,"u":[0.,0.],"v":[0.,0.]},
           {"a":1,"b":2,"u":[0.,0.],"v":[0.,0.]}]}
        orig=g.glyph
        try:
            g.glyph=s.glyph
            z,q=v.descriptor(graph)
            self.assertEqual(len(z),3)
            self.assertEqual(z[0][1].shape,(144,1024))
            self.assertEqual(z[1][1].shape,(80,1024))
            self.assertEqual(z[2][1].shape,(80,1024))
            self.assertTrue(np.isfinite(q).all())
            self.assertEqual(q[3],0)
        finally:g.glyph=orig

    def test_visible_missing(self):
        with self.assertRaises(engine.InvalidGeometry):
            v.point_descriptor(np.zeros((64,64),bool),v.VISIBLE)

    def test_matrix_set_parity(self):
        rng=np.random.default_rng(4)
        def make():return tuple((rng.normal(size=8).astype(np.float32),rng.normal(size=(4,8)).astype(np.float32)) for _ in range(3))
        z=[make() for _ in range(6)]
        old=v.matrix_set(z)
        z[2]=make()
        new=v.matrix_set(z,old,[2]);full=v.matrix_set(z)
        for (a,_),(b,_) in zip(new,full):np.testing.assert_allclose(a,b,rtol=0,atol=2e-6)

    def test_pins(self):self.assertEqual(len(v.verify()),41)

if __name__=="__main__":unittest.main()
