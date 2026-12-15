import unittest
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, box
from scipy.spatial import cKDTree
import persistent_structure_diagnosis as d

class Tests(unittest.TestCase):
    def test_archived_path_roundtrip(self):
        outer=Polygon([(0,0),(8,0),(8,8),(0,8)], [[(2,2),(2,4),(4,4),(4,2)]])
        region=MultiPolygon([outer,box(10,10,12,12)])
        data=d.v.path(region)
        self.assertTrue(d.read_path(data).equals(region))
        self.assertTrue(d.read_path("").is_empty)

    def test_matched_displacement_and_radius(self):
        s=d.q.center(d.q.insertion(d.q.joint_empty()[0],226001,"free_path"))
        p,w=d.a.arc_data(s.graph)
        m,k,info=d.macro_pair(s,[cKDTree(p+np.array([.3,1.]))])
        self.assertEqual(m.graph.edges,s.graph.edges)
        self.assertEqual(k.graph.edges,s.graph.edges)
        np.testing.assert_array_equal(m.graph.nodes[:,2],s.graph.nodes[:,2])
        self.assertAlmostEqual(info["macro_centered_rms"],info["rigid_centered_rms"],places=7)
        self.assertLessEqual(info["sample_control_max_move"],d.MAX_MOVE+1e-9)
        thin=d.radius_floor(s)
        self.assertTrue(np.all(thin.graph.nodes[:,2]==.85))
        self.assertEqual(thin.graph.edges,s.graph.edges)

    def test_restore_actual_serialization(self):
        s=d.q.center(d.q.insertion(d.q.joint_empty()[0],226001,"free_path"))
        s=s.surgery(add=box(10,10,11,11),cut=box(9,9,9.5,9.5))
        z=d.restore(d.q.serial(s))
        self.assertTrue(s.added.equals(z.added))
        self.assertTrue(s.cut.equals(z.cut))
        self.assertLess(s.region().symmetric_difference(z.region()).area,1e-8)

if __name__=="__main__":unittest.main()
