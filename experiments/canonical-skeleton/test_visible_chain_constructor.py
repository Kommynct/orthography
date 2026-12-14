import unittest
import numpy as np
import constructive_information as c
import vector_topology_constructor as v
import visible_chain_constructor as a

class Tests(unittest.TestCase):
    def test_chain_coverage_and_junction(self):
        g=v.vectorize(c.reachability()["junction"])
        desc,why=v.describe(g,22,c.quality(v.raster(v.path(g),112)))
        self.assertIsNone(why)
        model,isolated,report=a.graph_model(desc)
        self.assertEqual(report["edges"],report["covered_edges"])
        self.assertTrue(model)
        q=a.render_model(model,isolated,22)
        self.assertTrue(q.is_valid)
        self.assertFalse(q.is_empty)

    def test_closed_fit(self):
        theta=np.linspace(0,2*np.pi,65)
        p=np.rint(np.column_stack((25+12*np.sin(theta),25+12*np.cos(theta)))).astype(int)
        chain=[tuple(q) for i,q in enumerate(p) if i==0 or not np.array_equal(q,p[i-1])]
        self.assertEqual(chain[0],chain[-1])
        pp,cost=a.fit_chain(chain,lambda p:np.asarray(p,float))
        self.assertGreater(cost,0)
        np.testing.assert_allclose(pp[0][0],pp[-1][-1],atol=1e-10)
        for q,z in zip(pp,pp[1:]):
            np.testing.assert_allclose(q[-1],z[0],atol=1e-10)

    def test_actual_feature_attenuation(self):
        g=v.vectorize(c.reachability()["variable_radius"])
        desc,why=v.describe(g,22,c.quality(v.raster(v.path(g),112)))
        self.assertIsNone(why)
        r=a.perturbations([desc])
        self.assertEqual(len(r),2)
        self.assertTrue(all(q["retained_mass"]<1. for q in r))

    def test_reroute_shared_endpoint(self):
        ch={"curves":[np.asarray(c.line([0,0],[5,0])),
                      np.asarray(c.line([5,0],[10,0]))],
            "radii":[[1.]*4,[1.]*4],"terminal":[False,False]}
        q=a.reroute([ch],0,np.array([[0,0],[5,0],[10,0]]),1)[0]["curves"]
        np.testing.assert_array_equal(q[0][0],[0,0])
        np.testing.assert_array_equal(q[-1][-1],[10,0])
        np.testing.assert_allclose(q[0][-1],q[1][0],atol=1e-12)

if __name__=="__main__":
    unittest.main()
