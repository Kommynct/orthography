import unittest
import numpy as np
from shapely.geometry import Point, box, Polygon

import free_geometry_state as f
import latin_shape_access as q
import joint_axis_restoration as a
import vector_topology_constructor as v
import constructive_information as c

class Tests(unittest.TestCase):
    def test_empty_free_birth_disconnection_and_split(self):
        s=f.State()
        self.assertTrue(s.region().is_empty)
        p=np.asarray(c.line([7.,9.],[17.,9.]))
        s,ij=s.insert(p,[1.1,1.1])
        t,uv=s.insert(np.asarray(c.line([7.,16.],[17.,16.])),[1.1,1.1])
        self.assertEqual(v.curves.topology(t.region()),(2,0))
        self.assertFalse(a.connected(t.graph))
        u,k=t.split(0,.07)
        self.assertAlmostEqual(a.arc_data(u.graph)[1].sum(),a.arc_data(t.graph)[1].sum(),places=9)
        self.assertLess(t.region().symmetric_difference(u.region()).area,.05)
        z=u.delete(range(len(u.graph.edges)))
        self.assertTrue(z.region().is_empty)

    def test_attach_bridge_and_reversible_signed_surgery(self):
        s=f.State()
        pts=np.array([[8.,8.],[16.,8.],[16.,16.],[8.,16.]])
        ids=[]
        for i in range(4):
            j=(i+1)%4
            ends=(ids[-1] if ids else None,ids[0] if i==3 else None)
            s,(u,w)=s.insert(np.asarray(c.line(pts[i],pts[j])),[1.1,1.1],ends)
            if not ids:ids.append(u)
            if i!=3:ids.append(w)
        self.assertTrue(a.connected(s.graph))
        self.assertEqual(v.curves.topology(s.region()),(1,1))
        filled=s.surgery(add=box(8.,8.,16.,16.))
        self.assertEqual(v.curves.topology(filled.region()),(1,0))
        cut=Point(12.,12.).buffer(2.)
        holed=filled.surgery(cut=cut)
        self.assertEqual(v.curves.topology(holed.region()),(1,1))
        restored=holed.surgery(add=cut)
        self.assertLess(restored.region().symmetric_difference(filled.region()).area,1e-8)
        opened=s.delete([3])
        self.assertEqual(v.curves.topology(opened.region()),(1,0))

    def test_signed_region_without_axis_can_birth_fill_and_remove(self):
        s=f.State()
        g=box(8.,9.,16.,15.)
        t=s.surgery(add=g)
        self.assertTrue(t.region().equals(g))
        self.assertTrue(t.surgery(cut=g).region().is_empty)

    def test_signed_field_replay_multiple_components_counters(self):
        n=v.Native(24,24)
        g=Point(10.,12.).buffer(5.).difference(Point(10.,12.).buffer(2.)).union(Point(18.,12.).buffer(1.3))
        patch=q.signed_field(n,n.mesh(.25),g)
        t=f.State().surgery(add=patch)
        self.assertEqual(v.curves.topology(t.region()),(2,1))
        self.assertLess(q.region_rows(g,t.region())["relative_symmetric_difference"],.03)

    def test_nonzero_winding(self):
        ring=np.array([[0.,0.],[4.,0.],[4.,4.],[0.,4.]])
        self.assertEqual(q.winding(ring,[2.,2.]),1)
        self.assertEqual(q.winding(ring[::-1],[2.,2.]),-1)
        self.assertEqual(q.winding(ring,[5.,2.]),0)

if __name__=="__main__":
    unittest.main()
