import unittest

import numpy as np

import controlled_opportunities as c


class OpportunityTests(unittest.TestCase):
    def test_geometry_and_replay(self):
        rows = c.programs()
        self.assertEqual(len(rows),14)
        seen = set()
        for row in rows:
            for s in row:
                data = c.q.serial(s)
                wire = c.f.wire(data)
                if wire in seen:
                    continue
                seen.add(wire)
                copy = c.f.restore(data)
                self.assertTrue(s.region(.01).equals(copy.region(.01)))
        for k in range(6):
            s = rows[k][0]
            p = c.q.ga.path_lengths(s.graph)
            self.assertEqual(len(p),1)
            self.assertAlmostEqual(p[0],c.WIDTH if k%3==0 else c.bow_length(),places=8)
        self.assertGreater(c.bow_length(),c.WIDTH)
        for col,u,k in ((0,0,1),(1,0,8),(2,0,9),(2,10,12)):
            self.assertGreater(rows[u][col].region(.01).symmetric_difference(
                               rows[k][col].region(.01)).area,1.)
        for k,holes in ((0,1),(9,0),(10,1),(12,1)):
            self.assertEqual(c.v.curves.topology(rows[k][2].region(.01)),(1,holes))

    def test_axis_obstruction(self):
        rows = c.programs()
        for i,k,unchanged,other in ((0,1,12,11),(2,3,11,12)):
            for n in (10,unchanged):
                x,y = [c.a.axis_points(rows[n][m].graph) for m in (i,k)]
                np.testing.assert_array_equal(x,y)
                self.assertFalse(rows[n][i].region(.01).equals(rows[n][k].region(.01)))
                self.assertAlmostEqual(float((c.d.fields(x,c.d.IDENTITY)@c.d.fields(y,c.d.GRID).T).max()),1.,places=10)
            self.assertFalse(np.array_equal(c.a.axis_points(rows[other][i].graph),
                                            c.a.axis_points(rows[other][k].graph)))

    def test_strict_protection(self):
        x = np.full(2922,.74)
        x[0] = .92
        y = x.copy()
        y[0] = .89
        outcome = c.change(x,y,x,y,True)
        self.assertTrue(outcome["all"]["protected"])
        self.assertFalse(outcome["visible"]["protected"])
        self.assertFalse(c.change(x,y,x,y,False)["all"]["protected"])
        ref = y.copy()
        ref[0] = .9199999
        self.assertFalse(c.change(x,y,x,ref,True)["all"]["agreement"])
        y[-1] = np.nextafter(.74,np.inf)
        outcome = c.change(x,y,x,y,True)
        self.assertFalse(outcome["all"]["protected"])
        self.assertTrue(outcome["initial"]["protected"])
        self.assertEqual(outcome["additional"]["new"].tolist(),[2921])
        self.assertEqual([row["rows"] for row in outcome.values()],[2922,2916,906,2016])
