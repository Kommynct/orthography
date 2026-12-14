import unittest
import numpy as np
from shapely.geometry import Polygon
from shapely import affinity
import joint_inverse_core as core
import affine_region_exchange as a
import constructive_information as c
import vector_topology_constructor as v


class Tests(unittest.TestCase):
    def test_area_covariance(self):
        g=Polygon([(-3,-2),(3,-2),(3,2),(-3,2)])
        mu,C,W,U=a.moments(g)
        np.testing.assert_allclose(mu,[0,0],atol=1e-12)
        np.testing.assert_allclose(C,np.diag([3.,4/3]),atol=1e-12)
        np.testing.assert_allclose(W@C@W.T,np.eye(2),atol=1e-12)
        ring=g.difference(Polygon([(-1,-1),(1,-1),(1,1),(-1,1)]))
        _,C,_,_=a.moments(ring)
        np.testing.assert_allclose(C,np.diag([(24*3-4/3)/20,(24*4/3-4/3)/20]),atol=1e-12)

    def test_affine_equivalence_and_specificity(self):
        rows=a.analytic_controls()
        for key,row in rows.items():
            residuals=[v["residual"] for v in row["witnesses"].values()]
            if row["expected"]=="exact_transform":
                self.assertLess(max(residuals),2e-6,key)
            else:
                self.assertGreater(min(residuals),.02,key)

    def test_polygon_roundtrip(self):
        for label in ("variable_radius","closed","disconnected"):
            g=v.vectorize(c.reachability()[label])
            q=a.parse_path(v.path(g))
            self.assertLess(a.distance(g,q),1e-12,label)

    def test_fixed_witness_joint_derivative(self):
        basis=core.FieldBasis(22,3,24)
        coeff,_=core.collective_birth(basis,basis.empty(3))
        row={"matrix":[[.93,.25],[-.12,1.08]],"offset":[2.,-1.]}
        w=a.FixedWitness(basis,0,1,row,"test")
        z,j=w.row(coeff)
        d=np.sin(np.arange(coeff.size)+.2).reshape(coeff.shape)
        d/=np.linalg.norm(d)
        eps=1e-5
        fd=(w.row(coeff+eps*d)[0]-w.row(coeff-eps*d)[0])/(2*eps)
        self.assertAlmostEqual(j@d.ravel(),fd,delta=2e-6)
        self.assertTrue(np.any(j[:basis.d]))
        self.assertTrue(np.any(j[basis.d:2*basis.d]))
        self.assertFalse(np.any(j[2*basis.d:]))

    def test_witness_search_symmetric_distance(self):
        g=v.vectorize(c.reachability()["junction"])
        q=affinity.scale(g,xfact=1.3,yfact=.75,origin="centroid")
        one,two=a.bidirectional(g,q).values()
        self.assertLess(one["residual"],2e-6)
        self.assertLess(two["residual"],2e-6)


if __name__=="__main__":
    unittest.main()
