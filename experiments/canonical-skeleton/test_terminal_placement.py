import unittest

import numpy as np

import terminal_placement as t


class PlacementTests(unittest.TestCase):
    def test_factors(self):
        y = np.full((4,len(t.IDS)),.4)
        y[:,t.PAIR] = np.array([.85,.75,.85,.75])[:,None]
        self.assertEqual(t.compare(y)["decision"],"NEITHER_PLACEMENT")
        y[:,t.PAIR] = np.array([.85,.85,.74,.74])[:,None]
        report = t.compare(y)
        self.assertEqual(report["decision"],"BOTH_PLACEMENTS")
        self.assertEqual(report["contrasts"]["S0-T0"]["pair"]["repaired"],1014)
        self.assertEqual(report["interaction"],0)
        y[3,t.PAIR] = .86
        self.assertEqual(t.compare(y)["decision"],"PLACEMENT_DEPENDENT")
        y[0,0] = np.nan
        with self.assertRaises(ValueError):
            t.compare(y)

    def test_row_order_and_slices(self):
        self.assertEqual([int((t.LAYER==k).sum()) for k in (-1,0,1,2)],[6,900,2016,3168])
        self.assertEqual([r for k,r in zip(t.LAYER,t.IDS) if k<=0],t.j.index(5))
        self.assertEqual([r for k,r in zip(t.LAYER,t.IDS) if k<=1],t.j.index(9))

    def test_lineage(self):
        arms,d,_ = t.inputs()
        self.assertTrue(np.linalg.norm(d)>.1)
        for a,b in ((0,2),(1,3)):
            x,y = arms[a][2].graph.nodes,arms[b][2].graph.nodes
            np.testing.assert_allclose(x[:5],y[:5],rtol=0,atol=1e-10)
            self.assertGreater(np.linalg.norm(x[5]-y[5]),1.)
