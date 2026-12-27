import unittest

import numpy as np

import description_models as dm
import redraw_audit as run
import verify_redraw_audit as verify
from response_audit import read


class RedrawTests(unittest.TestCase):
    def test_one_float_below_half_does_not_become_a_tie(self):
        # The real sum is one binary64 step below .5 plus one. The
        # floating evaluation rounds that sum to 1.5 before rounding to pixels.
        t = np.array([np.nextafter(.5,0.),.5,np.nextafter(.5,1.)])
        c = np.array([[1.,2.],[2.,3.]])
        self.assertEqual(np.rint(dm._evaluate("line",c,t))[0,0],2)
        self.assertEqual(verify.oracle("line",c,t).tolist(),[[1,2],[2,2],[2,3]])

    def test_flat_coordinates_and_half_even_rounding(self):
        t = np.linspace(0.,1.,257)
        for value,want in ((31.5,32),(30.5,30),(-1.5,-2),(np.nextafter(31.5,0.),31)):
            c = np.array([[value,3.],[value,28.],[value,50.]])
            for name,pts in (("line",c[::2]),("quadratic",c)):
                with self.subTest(value=value,name=name):
                    pix = verify.oracle(name,pts,t)
                    self.assertTrue((pix[:,0]==want).all())
                    self.assertTrue(np.array_equal(pix,verify.oracle(name,pts[::-1],t)[::-1]))
        with self.assertRaises(ValueError):
            dm.exact_pixels("line",c[:2],np.array([np.nan]))

    def test_known_quadratic_uses_every_control(self):
        t = np.array([0.,.25,.5,.75,1.])
        c = np.array([[0.,0.],[6.,4.],[0.,8.]])
        self.assertEqual(verify.oracle("quadratic",c,t).tolist(),[[0,0],[2,2],[3,4],[2,6],[0,8]])
        step = dm.Primitive(0,8,"quadratic",c,1.5,0.)
        path = [(0,i) for i in range(9)]
        original = dm.rasterize(path,[step],(10,10))
        mapped = dm.rasterize(path,[step],(10,10),rounder=verify.oracle)
        self.assertTrue(original.any() and mapped.any())
        self.assertTrue(np.array_equal(original,dm.rasterize(path,[step],(10,10))))

    def test_default_replays_original_exclusion(self):
        out = run.BASE
        self.assertEqual(read(out/"start-guards.json")["misses"],[[0,19,0,1],[0,31,0,1]])
        self.assertEqual(read(out/"end-guards.json")["misses"],[])
        self.assertFalse(read(out/"verification.json")["decision"]["replace"])
        with np.load(out/"start-audit-pixels.npz",allow_pickle=False) as f:
            for p in (19,31):
                raw,mini = f["masks_14"][0,p].astype(bool)
                (x,y),*rest = run.sv.d.v.engine.observer_skeleton_stages(f["ink"][0,p],run.sv.CFG)
                self.assertTrue(np.array_equal(raw,x) and np.array_equal(mini,y))
                self.assertEqual(run.sv.incidence(y),(1,0,0,5,3))


if __name__=="__main__":
    unittest.main()
