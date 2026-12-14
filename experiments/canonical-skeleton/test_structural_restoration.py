import unittest
import numpy as np
from shapely.geometry import Point
from shapely import affinity as sh
import structural_restoration as s
import constructive_information as c
import vector_topology_constructor as v
import joint_inverse_core as core
import affine_region_exchange as a


class Tests(unittest.TestCase):
    def test_balanced_peripheral_ink_is_not_centered(self):
        center=Point(12,12).buffer(2)
        split=Point(5,12).buffer(2**.5).union(Point(19,12).buffer(2**.5))
        one,two=[s.body_rows(v.raster(v.path(g),112),22) for g in (center,split)]
        self.assertLess(one["ink_center"]["centroid_squared"],1e-6)
        self.assertLess(two["ink_center"]["centroid_squared"],1e-6)
        self.assertGreater(two["ink_center"]["peripheral_excess"],one["ink_center"]["peripheral_excess"])
        self.assertEqual(one["native_components"],1)
        self.assertEqual(two["native_components"],2)

    def test_continuous_center_gradient(self):
        b=core.FieldBasis(22,3,24)
        q,_=core.collective_birth(b,b.empty(3))
        value,J=s.center_gradient(b,q)
        d=np.sin(np.arange(q.size)+.2).reshape(q.shape)
        d/=np.linalg.norm(d)
        eps=1e-5
        plus=s.center_gradient(b,q+eps*d)[0]
        minus=s.center_gradient(b,q-eps*d)[0]
        np.testing.assert_allclose((plus-minus)/(2*eps),(J*d).sum(1),atol=1e-7)

    def test_identical_skeleton_fails_even_with_affine_missing(self):
        g=v.vectorize(c.reachability()["junction"])
        p=v.path(g)
        r=s.evaluate_paths([p,p],["a","b"],22,affine_check=False)
        self.assertFalse(r["fine_visible_skeleton_pass"])
        self.assertFalse(s.structural_gate(r))
        self.assertFalse(s.reader_trial_allowed(r,r))
        for row in r["stages"].values():
            self.assertEqual(row["tested"],1)
            self.assertEqual(row["flags"],1)
        self.assertEqual(len(r["geometry"]["a"]["axes"]),6)

    def test_combined_transform_full_pair_guard(self):
        g=v.vectorize(c.reachability()["junction"],v.FINE_TOL)
        M=a.rotation(.37)@np.diag([-1.2,.77])@a.rotation(-.21)
        z=a.transform(g,M,[14.,3.])
        r=s.affine_audit([g,z],["a","b"])
        self.assertEqual(r["tested"],1)
        self.assertEqual(r["exact_flags"],1)
        self.assertLess(r["pairs"][0]["residual"],s.EXACT_CONTROL_TOL)

    def test_missing_affine_not_pass(self):
        r={"fine_visible_skeleton_pass":True,"expected_pairs":1,"affine":None}
        self.assertFalse(s.structural_gate(r))
        r["affine"]={"tested":0,"expected":1,"exact_flags":0}
        self.assertFalse(s.structural_gate(r))

if __name__=="__main__":
    unittest.main()
