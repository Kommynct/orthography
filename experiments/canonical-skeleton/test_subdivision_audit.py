import unittest

import numpy as np
from shapely.geometry import box

import subdivision_audit as d


class SubdivisionTests(unittest.TestCase):
    def test_intrinsic_geometry(self):
        base = d.instruments()
        for name in d.NAMES[:-1]:
            for i,(s,t) in enumerate(zip(base,d.arm(base,name),strict=True)):
                self.assertLessEqual(d.equivalence(s,t,name,i),1e-10)
                _,paths = d.independent_lengths(t.graph,name,i)
                np.testing.assert_allclose(paths,d.q.ga.path_lengths(s.graph),rtol=0,atol=1e-8)
        h = d.arm(base,"nested")[0].graph
        np.testing.assert_allclose(d.independent_lengths(h,"nested",0)[0],[.625,5,4.375])

    def test_non_equivalent(self):
        base = d.instruments()
        for i,(s,t) in enumerate(zip(base,d.arm(base,"physical"),strict=True)):
            with self.assertRaises(ValueError):
                d.equivalence(s,t,"original",i)
        s = base[1]
        t = d.arm(base,"early")[1]
        t.graph.nodes[-1,2] += .01
        with self.assertRaises(ValueError):
            d.equivalence(s,t,"early",1)
        t = d.arm(base,"speed")[0]
        t.graph.handles[0,0,0] -= 1
        with self.assertRaises(ValueError):
            d.equivalence(base[0],t,"speed",0)
        with self.assertRaises(ValueError):
            d.equivalence(s,s.surgery(add=box(3,3,4,4)),"original",1)

    def test_support_bounds(self):
        line,_,fork,loop = d.instruments(physical=True)
        inner,outer = d.envelope(line)
        actual = 19+np.pi*.95**2
        self.assertLess(inner.area,actual)
        self.assertGreater(outer.area,actual)
        self.assertAlmostEqual(min(d.independent_lengths(fork.graph,"physical",2)[1]),1.)
        self.assertEqual(d.v.curves.topology(loop.region(.01)),(1,0))
        self.assertEqual(d.v.curves.topology(d.instruments()[3].region(.01)),(1,1))

    def test_scores(self):
        p = np.array([[0.,1.],[1.1,2.],[2.,1.],[2.,3.]])
        grid = d.GRID[::43]
        np.testing.assert_allclose(d.fields(p,grid),d.a.old.point_vectors(p,grid),rtol=0,atol=1e-6)
        x = np.full(2922,.74)
        y = x.copy()
        y[0],y[1],y[-1] = .75,.74000001,.76
        v = d.contrast(x,y)
        self.assertEqual([v[k]["new"] for k in ("axis","initial","extra","all")],[1,1,1,3])
        self.assertEqual(v["initial"]["changed"],0)
        self.assertEqual(d.FIRST.sum(),906)
        self.assertEqual(d.AXIS.sum(),6)

    def test_signed_restart(self):
        for physical in (False,True):
            s = d.instruments(physical=physical)[3]
            t = d.j.foundation.archived.restore(d.q.serial(s))
            self.assertTrue(d.j.same_state(d.q.serial(s),d.q.serial(t)))
            self.assertEqual(d.v.path(s.region(.01)),d.v.path(t.region(.01)))
