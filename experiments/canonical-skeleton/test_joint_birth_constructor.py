import unittest
import numpy as np
import joint_birth_constructor as j
import vector_topology_constructor as v
import constructive_information as c

class Tests(unittest.TestCase):
    def test_fresh_path(self):
        g,a=j.whole_path(np.random.default_rng(j.SEED),22)
        self.assertTrue(g.is_valid)
        self.assertFalse(g.is_empty)
        self.assertTrue(a)
        self.assertGreaterEqual(g.bounds[0],1.65)
        self.assertLessEqual(g.bounds[2],22.35)

    def test_graph_relations(self):
        m=np.zeros((64,64),bool)
        m[12:52,31]=True
        a=j.relations(m)
        b=j.relations(np.rot90(m))
        self.assertAlmostEqual(j.relation_distance(a,b),0.)
        self.assertEqual(a["connected_pair_fraction"],1.)
        m[22:29,31]=False
        z=j.relations(m)
        self.assertLess(z["connected_pair_fraction"],1.)
        self.assertGreaterEqual(j.relation_distance(a,z),0.)

    def test_cohesion(self):
        g=v.vectorize(c.reachability()["variable_radius"])
        b=j.body(g,v.raster(v.path(g),112))
        self.assertEqual(b["vector_share"],1.)
        split=v.reachability(v.Native(24,24))["severed"]["geometry"]
        b=j.body(split,v.raster(v.path(split),112))
        self.assertLess(b["vector_share"],1.)

    def test_bend(self):
        g=v.vectorize(c.reachability()["closed"])
        z=j.bend_region(g,np.array([0.,1.]),1.5)
        self.assertIsNotNone(z)
        self.assertEqual(v.curves.topology(z),v.curves.topology(g))

if __name__=="__main__":
    unittest.main()
