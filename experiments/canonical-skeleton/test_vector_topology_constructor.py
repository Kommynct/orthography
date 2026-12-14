import unittest
import numpy as np
import constructive_information as c
import vector_topology_constructor as v
from shapely.geometry import Polygon
from signed_region import Native

class Tests(unittest.TestCase):
    def test_adaptive_sweeps(self):
        shapes=c.reachability()
        for name,topo in (("variable_radius",(1,0)),("junction",(1,0)),("closed",(1,1)),("disconnected",(2,0))):
            a=v.vectorize(shapes[name])
            b=v.vectorize(shapes[name],v.FINE_TOL)
            self.assertEqual(v.curves.topology(a),topo)
            self.assertEqual(v.curves.topology(b),topo)
            self.assertLess(a.hausdorff_distance(b),.10)
        self.assertTrue(v.vectorize(c.Shape()).is_empty)

    def test_signed_surgery(self):
        result=v.reachability(Native(24,24))
        for name,topo in (("filled",(1,0)),("cut",(1,1)),("severed",(2,0))):
            self.assertEqual(v.curves.topology(result[name]["geometry"]),topo,name)
        g=result["closed"]["geometry"]
        self.assertTrue(v.transaction(Polygon(),g,Polygon(),True).equals(g))

    def test_vector_export(self):
        g=v.vectorize(c.reachability()["closed"])
        data,report=v.export(g)
        self.assertTrue(data)
        self.assertEqual(report["selected_topology"],[1,1])
        self.assertLess(report["native"]["24"]["selected_vs_exact_area_mae"],.02)

    def test_repair(self):
        g=v.vectorize(c.reachability()["variable_radius"])
        moved=v.affinity.translate(g,xoff=10)
        restored=v.repair(moved,18)
        self.assertAlmostEqual(restored.area,g.area,places=6)
        self.assertTrue(restored.is_valid)
        self.assertGreaterEqual(restored.bounds[0],3.65)
        self.assertLessEqual(restored.bounds[2],20.35)
        self.assertAlmostEqual(restored.centroid.x,12,places=6)

if __name__=="__main__":
    unittest.main()
