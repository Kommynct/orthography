import unittest
import numpy as np
from shapely.geometry import Point, box

import free_geometry_state as f
import geometry_access_audit as q
import constructive_information as c
import vector_topology_constructor as v

class Tests(unittest.TestCase):
    def test_common_precision_signed_replay(self):
        s=f.State()
        s,_=s.insert(np.asarray(c.line([5.,12.],[19.,12.])),[1.1,1.1])
        target=Point(12.2,12.1).buffer(5.).difference(Point(12.2,12.1).buffer(2.))
        target=target.union(box(18.2,8.1,19.4,9.3))
        for grid in (q.GRID,q.CHECK_GRID):
            g=q.replay(s,target,grid)
            self.assertEqual(v.curves.topology(g),v.curves.topology(target))
            self.assertLess(g.symmetric_difference(target).area,1e-6)

    def test_precision_propagates_across_graph_operations(self):
        s=f.State(precision=q.GRID)
        s,_=s.insert(np.asarray(c.line([7.,12.],[17.,12.])),[1.1,1.2])
        s,_=s.split(0,.03)
        self.assertEqual(s.precision,q.GRID)
        self.assertEqual(s.replace_graph(s.graph).precision,q.GRID)
        self.assertEqual(s.delete([0]).precision,q.GRID)
        self.assertEqual(s.surgery(add=box(7.,8.,9.,9.)).precision,q.GRID)

    def test_coherent_length_ignores_exact_subdivision(self):
        s=f.State()
        p=np.array([[5.,12.],[5.,4.],[19.,20.],[19.,12.]])
        s,_=s.insert(p,[1.,1.2])
        h,_=s.split(0,.013)
        np.testing.assert_allclose(q.path_lengths(s.graph),q.path_lengths(h.graph),rtol=1e-9,atol=1e-9)
        self.assertLess(q.legacy_parts(h.graph,s.region().area)["metrics"]["shortest_edge"],1.5)
        self.assertGreater(q.path_lengths(h.graph)[0],1.5)

    def test_disconnected_and_counter_paths_survive(self):
        s=f.State()
        points=np.array([[8.,8.],[16.,8.],[16.,16.],[8.,16.]])
        ids=[]
        for i in range(4):
            j=(i+1)%4
            s,(u,w)=s.insert(np.asarray(c.line(points[i],points[j])),[1.,1.],
                              (ids[-1] if ids else None,ids[0] if i==3 else None))
            if not ids:ids.append(u)
            if i!=3:ids.append(w)
        s,_=s.insert(np.asarray(c.line([6.,20.],[10.,20.])),[1.,1.])
        np.testing.assert_allclose(q.path_lengths(s.graph),[4.,32.],atol=1e-9)
        h,_=s.split(2,.39)
        np.testing.assert_allclose(q.path_lengths(h.graph),[4.,32.],atol=1e-9)

if __name__=="__main__":
    unittest.main()
