"""Controls for orientation, genuine persistence and rejection of spurious branches."""
import unittest

import numpy as np

from adaptive_axes import chains
from adaptive_support import relation, geometry, targets, skeleton
from feasibility_observations import q


def line(points):
    return chains(points,[(k,k+1) for k in range(len(points)-1)])


class SupportTests(unittest.TestCase):
    def test_reversal_and_lost_bend(self):
        a = line([[0,0],[0,3],[5,3],[5,0]])
        self.assertTrue(relation(a,line(a.graph.points[::-1]),targets(a,0.)[1])["linked"])
        self.assertFalse(relation(a,line([[0,0],[5,0]]),targets(a,0.)[1])["linked"])
        self.assertFalse(relation(line([[0,0],[5,0]]),line([[0,0],[1,0]]),[])["linked"])
        for n in (1,-1):
            m = np.array([[0,1],[n,0]])
            moved = line(a.graph.points@m+[10,7])
            signs = targets(moved,0.)[1]
            self.assertEqual(len(signs),1)
            self.assertTrue(relation(moved,line(moved.graph.points[::-1]),signs)["linked"])

    def test_incidence_and_counter(self):
        mask = np.zeros((9,9),bool)
        mask[3,1:8] = True
        mask[3:8,4] = True
        v = skeleton(mask,np.asarray,np.zeros(2))
        self.assertEqual(len(v.paths),3)
        self.assertFalse(relation(line([[3,1],[3,7]]),v,[])["linked"])
        self.assertTrue(relation(v,v,[])["linked"])
        cycle = chains([[0,0],[1,0],[1,1],[0,1]],[(0,1),(1,2),(2,3),(3,0)])
        self.assertTrue(relation(cycle,cycle,[])["linked"])
        self.assertFalse(relation(cycle,v,[])["linked"])

    def test_dense_cubic_control(self):
        x = q.joint_empty()[0].insert([[5,7],[5,13],[17,13],[17,7]],[1.,1.])[0]
        p,h = geometry(x.graph)
        probes,signs = targets(p,h)
        self.assertGreater(h,0)
        self.assertEqual(len(signs),1)
        self.assertEqual(signs[0][:2],[0,1])
        self.assertGreater(len(probes),3)
        a,_ = geometry(x.graph,32)
        self.assertTrue(relation(p,a,signs)["linked"])


if __name__=="__main__":
    unittest.main()
