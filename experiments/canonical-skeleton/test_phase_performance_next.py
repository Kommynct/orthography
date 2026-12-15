import unittest

import numpy as np
from scipy import ndimage as ndi

import phase_performance as p
import phase_performance_next as n
import scalable_joint_search as scale

class Tests(unittest.TestCase):
    def test_vector_sweep_exact(self):
        radii=np.array([1.,1.1,1.2,1.3])
        for points in (np.array([[4.,5.],[6.,5.],[8.,5.],[10.,5.]]),
                       np.array([[4.,5.],[4.,15.],[16.,15.],[10.,5.]])):
            for tol in (p.v.TOL,p.v.FINE_TOL):
                self.assertEqual(p.pack(p.v.sweep(points,radii,tol)),
                                 p.pack(n.vector_sweep(points,radii,tol)))

    def test_bounded_maxima_with_ties(self):
        rng=np.random.default_rng(321)
        z=ndi.gaussian_filter(rng.random((80,32,32)).astype(np.float32),(0,1.15,1.15)).reshape(80,-1)
        z/=np.linalg.norm(z,axis=1,keepdims=True)
        z[1]=z[0]
        ref=z[[0,2,17,49]]
        old,ix=n.dense_maxima(ref,z)
        new,jx,stats=n.bounded_maxima(ref,n.projection(ref),z)
        np.testing.assert_allclose(old,new,rtol=0,atol=1e-6)
        np.testing.assert_allclose(old,np.einsum("ij,ij->i",ref,z[jx]),rtol=0,atol=1e-6)
        np.testing.assert_array_equal(old.astype(float)>p.q.sr.LIMIT,new.astype(float)>p.q.sr.LIMIT)
        self.assertEqual(stats["possible_pairs"],len(ref)*len(z))

    def test_exact_cache_and_incremental_parity(self):
        def sample(pts):
            return {"phases":[{"points":{k:np.asarray(pts,float) for k in p.q.VISIBLE}}]}
        a=sample([[2,2],[3,3],[4,4],[5,5]])
        b=sample([[2,2],[2,3],[3,4],[4,4]])
        c=sample([[2,2],[3,3],[4,3],[4,4]])
        with scale.inventory_size(2),n.CachedMeasurements(threads=2,budget=128*n.MIB) as fast:
            first=[[a],[b]];expanded=[[a,c],[b]]
            fast.measure(first,((0.,0.),))
            result=fast.measure(expanded,((0.,0.),))
            original=p.r.phase_tables(expanded,((0.,0.),))
            self.assertTrue(p.compare_rows(original,result,expanded)["flags_identical"])
            self.assertTrue(all(z["cache_hits"]>0 for z in fast.stats.values()))
            self.assertTrue(all(z["cache_bytes_conservative"]<=fast.budget for z in fast.stats.values()))

    def test_actual_materialization_and_transport(self):
        state=p.q.birth(p.q.joint_empty()[0],226001)
        task=(state,0,1,"performance_birth")
        old=n.w.materialize(*task)
        with n.geometry_optimizations():
            new=n.w.materialize(*task)
        self.assertLessEqual(n.compare_materialized(old,new),1e-9)
        packed=n.worker_materialize((n.pack_state(state),0,1,"performance_birth"))
        packed["s"]=state
        for d in n.descriptions(packed):d["region"]=p.unpack(d["region"])
        self.assertLessEqual(n.compare_materialized(old,packed),1e-9)

if __name__=="__main__":
    unittest.main()
