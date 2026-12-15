import unittest
from fractions import Fraction as F
import numpy as np

import structural_identity_orbits as o
import structural_identity_math as m
import structural_segment_support as s

class Tests(unittest.TestCase):
    def test_extreme_affine_and_subdivision(self):
        g=m.cubic_points([(0,0),(2,5),(5,-1),(8,3)])
        for M in (((F(1,10**12),0),(0,10**12)),((-2,3),(4,1)),((1,3),(0,1))):
            h=o.transformed(g,M,(F(3,7),-9))
            r=s.compare(s.normalize(g),s.normalize(h))
            self.assertTrue(r["available"]);self.assertLess(r["sampled"],1e-6)
            self.assertLessEqual(r["lower"],1e-6)
        g=o.graph([(0,0),(4,0),(4,4)],[(0,1),(1,2)])
        h=o.graph([(4,4),(2,0),(0,0),(4,0),(4,2)],[(2,1),(1,3),(3,4),(4,0)])
        self.assertLess(s.compare(s.normalize(g),s.normalize(h))["sampled"],1e-6)

    def test_edge_loss_with_same_vertices(self):
        points=[(0,0),(4,0),(6,3),(3,7),(1,4)]
        g=o.graph(points,[(0,1),(1,2),(2,3),(3,4),(4,0)])
        h=o.graph(points,g.edges[:-1])
        r=s.compare(s.normalize(g),s.normalize(h))
        self.assertGreater(r["sampled"],.1)
        self.assertGreater(r["lower"],0.)
        self.assertLessEqual(r["lower"],r["upper"])

    def test_rank_strata_and_isolated_points(self):
        a=s.normalize(o.graph([(0,0)],[]))
        b=s.normalize(o.graph([(0,0),(3,0)],[(0,1)]))
        self.assertFalse(s.compare(a,b)["available"])
        self.assertLess(s.compare(a,a)["sampled"],1e-9)
        g=o.graph([(0,0),(2,0),(3,0),(5,0)],[(0,1),(2,3)])
        h=o.transformed(g,((0,3),(-2,4)),(2,-8))
        self.assertLess(s.compare(s.normalize(g),s.normalize(h))["sampled"],1e-9)
        i=o.graph([(0,0),(2,0),(3,0)],[(0,1)])
        z=s.compare(s.normalize(i),s.normalize(i))
        self.assertEqual(z["directed_isolated_max"],[0.,0.])

    def test_bounds_and_directional_refinement(self):
        a=o.graph([(0,0),(2,1),(3,4),(7,3)],[(0,1),(1,2),(2,3)])
        b=o.graph([(0,0),(2,1),(3,4),(8,3)],[(0,1),(1,2),(2,3)])
        coarse=s.compare(s.normalize(a,.2),s.normalize(b,.2),36)
        fine=s.compare(s.normalize(a,.05),s.normalize(b,.05),144)
        self.assertLessEqual(coarse["lower"],fine["upper"]+1e-8)
        self.assertLessEqual(fine["lower"],coarse["upper"]+1e-8)
        self.assertLessEqual(fine["quadrature_cover"],.025+1e-8)
        reverse=s.compare(s.normalize(b,.05),s.normalize(a,.05),144)
        self.assertAlmostEqual(fine["sampled"],reverse["sampled"],places=6)

if __name__=="__main__":unittest.main()
