import unittest
import numpy as np
import shapely as S
from shapely.geometry import box

import phase_performance as p
import scalable_joint_search as scale

class Tests(unittest.TestCase):
    def test_exact_raster_rows_only(self):
        grid=((1.,1.,False,0),(2.,2.,False,0),(3.,3.,False,0),(1.,2.,False,0))
        z=np.array([[[1.,0.]],[[1.,0.]],[[1.,1e-9]],[[1.,0.]]],np.float32)
        compact,ids=p.compact(z,grid)
        np.testing.assert_array_equal(ids,[0,2,3])
        np.testing.assert_array_equal(compact,z[ids])

    def test_descriptor_preserves_original_full_grid(self):
        pts=np.array([[2.,2.],[2.,3.],[3.,4.],[4.,4.],[5.,4.]])
        original=p.a.old.point_vectors(pts,p.a.old.FINE)
        compact,ids=p.descriptor(p.centered(pts),tuple(p.a.old.FINE))
        np.testing.assert_allclose(compact,original[ids],rtol=0,atol=1e-7)
        # Every removed original vector has an equivalent retained vector.
        retained={row.tobytes() for row in compact}
        self.assertTrue(all(row.tobytes() in retained for row in original))

    def test_incremental_table_parity_and_centered_reuse(self):
        def sample(pts):
            return {"phases":[{"points":{k:np.asarray(pts,float) for k in p.q.VISIBLE}}]}
        a=sample([[2,2],[3,3],[4,4],[5,5]])
        b=sample([[2,2],[2,3],[3,4],[4,4]])
        c=sample([[2,2],[3,3],[4,3],[4,4]])
        translated=sample([[4,4],[5,5],[6,6],[7,7]])
        with scale.inventory_size(2),p.Measurements(threads=2) as fast:
            first=[[a],[b]]
            expanded=[[a,c,translated],[b]]
            fast.measure(first,((0.,0.),))
            new=fast.measure(expanded,((0.,0.),))
            old=p.r.phase_tables(expanded,((0.,0.),))
            self.assertTrue(p.compare_rows(old,new,expanded)["flags_identical"])
            self.assertTrue(all(z["cached_directional_scores"]==4 for z in fast.stats.values()))
            self.assertTrue(all(z["unique_centered"]==3 for z in fast.stats.values()))

    def test_transport_preserves_wkb_and_precision(self):
        g=S.set_precision(box(2.,3.,8.,9.),1e-9)
        blob=p.pack(g)
        self.assertEqual(p.pack(p.unpack(blob)),blob)

if __name__=="__main__":
    unittest.main()
