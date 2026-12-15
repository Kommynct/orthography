import unittest
import numpy as np
from shapely import affinity
from shapely.geometry import box
import shapely as S

import phase_performance as p
import phase_performance_next as n
import phase_performance_deep as d
import fast_description_models as fast
import description_models as original
import scalable_joint_search as scale

class Tests(unittest.TestCase):
    def test_packed_float_bits(self):
        z=np.zeros((3,1024),np.float32)
        z[0,3]=np.float32(-0.)
        z[0,9]=np.float32(.31);z[2,100]=np.float32(-.82)
        ix=np.array([0,7,15],np.intp)
        item=d.pack_descriptor(z,ix)
        back,indices=d.unpack_descriptor(item)
        np.testing.assert_array_equal(z.view(np.uint32),back.view(np.uint32))
        np.testing.assert_array_equal(indices,ix)
        self.assertLess(d.descriptor_bytes(item),z.nbytes+ix.nbytes)

    def test_packed_incremental_full_grid(self):
        def sample(pts):
            return {"phases":[{"points":{k:np.asarray(pts,float) for k in p.q.VISIBLE}}]}
        a=sample([[2,2],[3,3],[4,4],[5,5]])
        b=sample([[2,2],[2,3],[3,4],[4,4]])
        c=sample([[2,2],[3,3],[4,3],[4,4]])
        with scale.inventory_size(2),d.PackedChannels(count=2,budget=256*n.MIB) as pool:
            pool.measure([[a],[b]],((0.,0.),))
            opts=[[a,c],[b]]
            measured=pool.measure(opts,((0.,0.),))
            ref=p.r.phase_tables(opts,((0.,0.),))
            self.assertTrue(p.compare_rows(ref,measured,opts)["flags_identical"])
            self.assertTrue(all(s["cache_hits"]>0 for s in pool.stats.values()))

    def test_dp_exact_primitive_choices(self):
        rng=np.random.default_rng(1287)
        for k in range(24):
            points=np.cumsum(np.column_stack((np.ones(12+k),rng.integers(-1,2,12+k))),axis=0).astype(int)
            chain=[tuple(x) for x in points]
            for t0,t1 in ((False,False),(True,False),(False,True),(True,True)):
                a=original.describe_chain(chain,t0,t1,2.5,3.)
                b=fast.describe_chain(chain,t0,t1,2.5,3.)
                self.assertEqual(len(a),len(b))
                for x,y in zip(a,b,strict=True):
                    self.assertEqual((x.start,x.end,x.kind,x.cost,x.max_error),(y.start,y.end,y.kind,y.cost,y.max_error))
                    np.testing.assert_array_equal(x.coordinates,y.coordinates)

    def test_exported_ink_worker_exact_signed_geometry(self):
        s=p.q.birth(p.q.joint_empty()[0],226001)
        patch=affinity.translate(S.set_precision(box(7,8,9,10),.001),xoff=.00037,yoff=.00021)
        signed=p.q.f.State(s.graph,patch,s.cut,s.precision)
        tasks=[(x,0,j+1,"performance_birth") for j,x in enumerate((s,signed))]
        old=[d.w.materialize(*task) for task in tasks]
        for fast_dp in (False,True):
            with d.VisiblePool(count=2,fast_dp=fast_dp) as pool:
                new=pool.materialize(tasks)
            self.assertLessEqual(max(n.compare_materialized(x,y) for x,y in zip(old,new,strict=True)),1e-9)

if __name__=="__main__":
    unittest.main()
