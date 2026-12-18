import unittest

import numpy as np

import rival_support as r


class RivalSupportTests(unittest.TestCase):
    def test_linkage_requires_the_recorded_connections(self):
        mask = np.zeros((31, 31), bool)
        mask[15, 8:23] = True
        mask[13:21, 8] = mask[13:21, 22] = True
        sites = np.array([[8., 15.], [22., 15.]])
        def frame(p):
            return np.array(p[::-1], float)
        self.assertTrue(r.linkage(mask, frame, sites))
        self.assertFalse(r.linkage(mask, frame, sites+2))
        cut = r.sv.prune(mask, 2.)
        self.assertEqual(r.sv.sk.topology(mask), r.sv.sk.topology(cut))
        self.assertFalse(r.linkage(cut, frame, sites))
        mask[15, 4:27] = True
        self.assertFalse(r.linkage(mask, frame, sites))

    def test_programs_and_area(self):
        rows = r.programs()
        self.assertEqual(tuple(rows), r.NAMES)
        self.assertEqual(len(rows), 14)
        seen = set()
        for name, row in rows.items():
            self.assertEqual(len(row), 4)
            s = row[3]
            serial = r.q.serial(s)
            self.assertTrue(r.c.f.restore(serial).region(.01).equals(s.region(.01)))
            seen.add(r.c.f.wire(serial))
            _, mode, tabs = r.CASES[name[:-1]]
            low, high = r.d.envelope(s)
            expected = r.expected_area(mode, tabs)
            self.assertLessEqual(low.area, expected)
            self.assertGreaterEqual(high.area, expected)
        self.assertEqual(len(seen), 10)
        for key in ("both", "diagonal", "tabs"):
            _, mode, tabs = r.CASES[key]
            self.assertAlmostEqual(r.expected_area(mode,tabs)-r.expected_area(0,False), 8*r.R**2)

    def test_allocation_and_position(self):
        rows = r.programs()
        base = rows["bend0"][3]
        def delta(key):
            return (rows[key+"0"][3].graph.nodes-base.graph.nodes)[:, 1]/r.R
        np.testing.assert_allclose(delta("both"), [-1, 1, -1, 1])
        np.testing.assert_allclose(delta("diagonal"), [-2, 0, 0, 2])
        np.testing.assert_array_equal(delta("tabs"), np.zeros(4))
        for name in r.CASES:
            p, q = rows[name+"0"], rows[name+"1"]
            for i in range(3):
                self.assertEqual(r.c.f.wire(r.q.serial(p[i])), r.c.f.wire(r.q.serial(q[i])))
            np.testing.assert_allclose(q[3].graph.nodes[:, :2], p[3].graph.nodes[:, :2]+r.SHIFTS[1])

    def test_protection(self):
        x, y = np.zeros(2922), np.zeros(2922)
        x[1] = .85
        y[1] = .68
        self.assertTrue(r.decision(x,y,x,y,True)["all"]["protected_excess"])
        self.assertFalse(r.decision(x,y,x,y,False)["all"]["protected_excess"])
        z = y.copy()
        z[-1] = .75
        self.assertFalse(r.decision(x,y,x,z,True)["all"]["protected_excess"])
        rows = r.decision(x,z,x,z,True)
        self.assertTrue(rows["initial"]["protected_excess"])
        self.assertFalse(rows["all"]["protected_excess"])
        self.assertFalse(r.decision(y,y*0,y,y*0,True)["all"]["protected_excess"])
