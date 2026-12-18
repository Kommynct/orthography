import unittest

import numpy as np

import junction_response as c


class JunctionResponseTests(unittest.TestCase):
    def test_matched_geometry(self):
        cases = c.programs()
        self.assertEqual(tuple(cases), c.NAMES)
        self.assertEqual(len(c.NAMES), 22)
        tee = cases["both0"][1].graph
        fan = cases["fanBoth0"][1].graph
        base, lengths, _ = c.axes(tee)
        for key in c.NAMES:
            parent, mode = c.spec(key)
            state = cases[key][1]
            g = state.graph
            site, span, unit = c.axes(g)
            self.assertEqual(g.edges,tee.edges)
            np.testing.assert_array_equal(g.nodes[:,2],tee.nodes[:,2])
            np.testing.assert_allclose(span,lengths,rtol=0,atol=1e-10)
            angles = [120]*3 if mode in ("fan","centered") else [90,90,180]
            np.testing.assert_allclose(sorted(c.gaps(unit)),angles,rtol=0,atol=1e-10)
            if mode in ("fan","tee","turn"):
                np.testing.assert_allclose(site,base)
            if mode!="turn":
                target = fan if mode in ("fan","slide") else tee
                np.testing.assert_allclose(c.center(g),c.center(target))
            for i in (0,2,3):
                self.assertEqual(c.q.serial(cases[key][i]),c.q.serial(cases[parent][i]))
            restored = c.r.c.f.restore(c.q.serial(state))
            self.assertTrue(state.region(.01).equals(restored.region(.01)))
        self.assertGreater(np.linalg.norm(c.center(fan)-c.center(tee)),0)
        np.testing.assert_array_equal(tee.nodes[[1,3]],fan.nodes[[1,3]])
        with self.assertRaises(ValueError):
            c.variants(cases["fanBoth0"][1])

    def test_incidence_and_correspondence(self):
        unit = np.array([[0.,-1.],[0.,1.],[1.,0.]])
        def frame(p):
            return np.array(p[::-1],float)
        m = np.zeros((15,15),bool)
        m[2:13,7] = m[7,7:13] = True
        site = np.array([7.,7.])
        good = c.terminal_view(m,frame,site,unit)
        self.assertTrue(good["linked"])
        np.testing.assert_allclose(sorted(good["gaps"]),[90,90,180])
        self.assertFalse(c.terminal_view(m,frame,site+2,unit)["linked"])
        self.assertFalse(c.terminal_view(m,frame,site,-unit)["linked"])
        m[7,2:8] = True
        self.assertFalse(c.terminal_view(m,frame,site,unit)["linked"])

    def test_directions_and_nested_alternatives(self):
        masks = np.array([[1,0,0],[1,1,0],[1,1,1]],bool)
        left = np.zeros((2,2,3))
        right = np.zeros_like(left)
        left[0,1] = [.5,.71,.80]
        right[1,0] = [.2,.76,.79]
        right[0,1] = [.73,.70,.81]
        right[0,0] = [.76,.4,.4]
        v = c.remax(left,right,masks)
        np.testing.assert_array_equal(v,[[.76,.5,.73,0],[.76,.76,.73,0],[.76,.80,.81,0]])
        self.assertEqual(c.grids(c.d.GRID).sum(axis=1).tolist(),[240,1104,1200])
        with self.assertRaises(ValueError):
            c.remax(left,right,masks[::-1])

    def test_complete_routes_and_reversals(self):
        self.assertIsNone(c.routes(set())["minimum_width"])
        self.assertEqual(c.routes({(0,7)})["minimum_width"],3)
        self.assertEqual(c.routes({(0,3),(3,7),(0,7)})["minimum_width"],2)
        edges = {(0,1),(1,3),(3,2),(2,6),(6,7)}
        result = c.routes(edges)
        self.assertEqual(result["minimum_width"],1)
        self.assertEqual(len(result["steps"]),6)
        self.assertFalse(any(all(x) for x in result["steps"].values()))
        self.assertEqual(result["paths"]["1"]["fanBoth"],
                         ["line","bend","both","tips","fanTips","fanBoth"])

    def test_three_edit_obstruction(self):
        scores = np.zeros((8,2922))
        scores[0,1] = .90
        for k in range(1,7):
            scores[k,k+1] = .78
        def ok(i,k):
            x,y = scores[i],scores[k]
            rows = c.r.decision(x,y,x,y,True)
            return all(rows[key]["protected_excess"] for key in ("all","visible"))
        edges = {(i,k) for i in range(8) for k in range(8) if i!=k and ok(i,k)}
        self.assertEqual(c.routes(edges)["minimum_width"],3)
        scores[1,2] = 0
        scores[1,1] = .82
        self.assertTrue(ok(0,1))
        self.assertEqual(c.routes(edges|{(0,1)})["minimum_width"],2)
