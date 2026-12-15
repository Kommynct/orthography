import unittest

import numpy as np
from scipy import ndimage as ndi

import phase_performance as p
import phase_performance_next as n
import phase_performance_deep as d
import phase_performance_sparse as s
import scalable_joint_search as scale

class Tests(unittest.TestCase):
    def test_sparse_filter_exact_bits(self):
        rng=np.random.default_rng(21)
        z=np.zeros((17,32,32),np.float32)
        idx=rng.integers(0,z.size,700)
        z.ravel()[idx]=rng.random(700,dtype=np.float32)
        z[0,0,0]=1.
        z[1,-1,-1]=1.
        y=ndi.gaussian_filter1d(z,1.15,axis=1,mode="reflect",truncate=4.0)
        np.testing.assert_array_equal(y.view(np.uint32),s.active_filter(z,1).view(np.uint32))
        expected=ndi.gaussian_filter(z,(0,1.15,1.15))
        actual=s.active_filter(s.active_filter(z,1),2)
        np.testing.assert_array_equal(expected.view(np.uint32),actual.view(np.uint32))

    def test_actual_full_grid_descriptor(self):
        for pts in (np.array([[2,2],[3,3],[4,3],[5,4]],float),
                    np.array([[0,0],[0,1],[0,2],[0,3],[0,4]],float),
                    np.random.default_rng(6).normal(size=(84,2))):
            z=p.centered(pts);grid=tuple(p.a.old.FINE)
            a,ai=p.descriptor(z,grid);b,bi=s.sparse_descriptor(z,grid)
            np.testing.assert_array_equal(ai,bi)
            np.testing.assert_array_equal(a.view(np.uint32),b.view(np.uint32))

    def test_overflow_reuse_both_tiers(self):
        # One channel's full budget is deliberately too small for an entire
        # descriptor. Auxiliary storage and exact reconstruction still work.
        points=[np.array([[2,2],[3,3],[4,3],[5,4]],float),
                np.array([[2,2],[2,3],[3,4],[4,4]],float),
                np.array([[2,2],[3,4],[4,4],[5,4]],float)]
        expected=p.r.directional_scores(points)
        for tier in ("splat","vertical"):
            cache=s.SparseMeasurements(budget=4*n.MIB,channels=1,tier=tier)
            cache.scores("axis",points[:2])
            result=cache.scores("axis",points)
            np.testing.assert_allclose(expected[0],result[0],rtol=0,atol=1e-6)
            np.testing.assert_array_equal(expected[0]>.74,result[0]>.74)
            self.assertGreater(cache.stats["axis"].get("aux_hits",0),0)
            self.assertLessEqual(cache.stats["axis"]["auxiliary_bytes"],cache.aux_budget)

    def test_original_nine_phase_group_parallel(self):
        def option(points):
            return {"phases":[{"points":{k:np.asarray(points,float) for k in p.q.VISIBLE}}
                              for _ in p.r.AUDIT_PHASES]}
        opts=[[option([[2,2],[3,3],[4,4]])],[option([[2,2],[2,3],[3,4]])]]
        with scale.inventory_size(2):
            original=p.r.phase_tables(opts,p.r.AUDIT_PHASES)
            parallel=n.parallel_original_groups([opts],p.r.AUDIT_PHASES)[0]
            report=p.compare_rows(original,parallel,opts)
            self.assertTrue(report["flags_identical"])
            self.assertLessEqual(report["tensor_max_error"],1e-6)

if __name__=="__main__":
    unittest.main()
