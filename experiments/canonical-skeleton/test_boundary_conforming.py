import unittest
import numpy as np
from shapely.geometry import Point, box
import shapely as S

import boundary_conforming as b
import boundary_access_controls as q
import free_geometry_state as f
import constructive_information as c
import vector_topology_constructor as v

class Tests(unittest.TestCase):
    def test_subcell_components_and_holes(self):
        # All lie inside a single coarse cell; vertex signs alone cannot
        # encode this arrangement. No size-based removal permitted.
        target=box(4.1,4.1,5.8,5.8).difference(box(4.6,4.6,4.9,4.9))
        target=target.union(box(5.85,5.85,5.95,5.95))
        for spacing in (1.,2.,3.):
            g=q.partition(target,spacing)
            self.assertEqual(v.curves.topology(g),(2,1))
            self.assertLess(g.symmetric_difference(target).area,1e-7)

    def test_slanted_crossing_and_signed_replay(self):
        from shapely import affinity
        p=affinity.rotate(box(5.,11.,19.,13.),31.)
        target=p.union(affinity.rotate(p,82.)).difference(Point(12.,12.).buffer(.8))
        patch=q.partition(target)
        s=f.State(precision=q.PRECISION)
        s,_=s.insert(np.asarray(c.line([5.,12.],[19.,12.])),[1.1,1.1])
        g=q.q.replay(s,patch,q.PRECISION)
        self.assertEqual(v.curves.topology(g),v.curves.topology(target))
        self.assertLess(g.symmetric_difference(target).area,1e-6)

    def test_arbitrary_cubic_boundary_and_reversed_counter(self):
        def loop(points):
            return np.stack([c.line(p,q) for p,q in zip(points,np.roll(points,-1,axis=0))])
        outer=loop(np.array([[6.,6.],[18.,6.],[17.,18.],[7.,17.]]))
        outer[0,1:3,1]-=3.
        inner=loop(np.array([[10.,10.],[10.,14.],[14.,14.],[14.,10.]]))
        patch=b.cubic_region([outer,inner])
        self.assertEqual(v.curves.topology(patch),(1,1))
        s=f.State(precision=q.PRECISION).surgery(add=patch)
        self.assertEqual(v.curves.topology(s.region()),(1,1))
        filled=s.surgery(add=box(10.,10.,14.,14.))
        self.assertEqual(v.curves.topology(filled.region()),(1,0))

    def test_self_intersection_winding(self):
        points=np.array([[7.,7.],[17.,17.],[7.,17.],[17.,7.]])
        z=np.stack([c.line(p,q) for p,q in zip(points,np.roll(points,-1,axis=0))])
        g=b.cubic_region([z])
        self.assertTrue(g.is_valid)
        self.assertAlmostEqual(g.area,50.,places=6)

if __name__=="__main__":
    unittest.main()
