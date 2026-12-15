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

    def test_actual_materialization_without_transport(self):
        # Real births, including signed and translated geometry.
        from shapely import affinity
        import shapely as S
        from shapely.geometry import box
        state=p.q.birth(p.q.joint_empty()[0],226001)
        translated=affinity.translate(S.set_precision(box(7,8,9,10),.001),
                                      xoff=.00037,yoff=.00021)
        signed=p.q.f.State(state.graph,translated,state.cut,state.precision)
        tasks=[(s,0,j+1,"performance_birth") for j,s in enumerate((state,signed))]
        original=[n.w.materialize(*task) for task in tasks]
        for threads in (0,2):
            new=n.optimized_materialize(tasks,threads=threads)
            self.assertLessEqual(max(n.compare_materialized(x,y) for x,y in zip(original,new)),1e-9)
            self.assertTrue(all(z["s"] is task[0] for z,task in zip(new,tasks)))

    def test_numeric_worker_parity(self):
        def sample(pts):
            return {"phases":[{"points":{k:np.asarray(pts,float) for k in p.q.VISIBLE}}]}
        a=sample([[2,2],[3,3],[4,4],[5,5]])
        b=sample([[2,2],[2,3],[3,4],[4,4]])
        with scale.inventory_size(2):
            options=[[a],[b]]
            old=p.r.phase_tables(options,((0.,0.),))
            with n.ParallelChannelMeasurements(count=2,cache=False) as parallel:
                new=parallel.measure(options,((0.,0.),))
            self.assertTrue(p.compare_rows(old,new,options)["flags_identical"])

if __name__=="__main__":
    unittest.main()
