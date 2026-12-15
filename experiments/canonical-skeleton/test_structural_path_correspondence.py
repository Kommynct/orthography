import unittest
import numpy as np

import structural_metric_graph as metric
import structural_path_correspondence as c

def make(points,edges):
    return c.decompose(metric.build(points,edges))

class Tests(unittest.TestCase):
    def test_subdivision_and_permuted_path(self):
        a=make([[0,0],[1,2],[4,2]],[(0,1),(1,2)])
        b=make([[4,2],[2.5,2],[1,2],[0,0]],[(0,1),(1,2),(2,3)])
        r=c.compare(a,b)
        self.assertEqual(r["status"],"matched")
        np.testing.assert_allclose(r["metrics"],0.,atol=1e-8)

    def test_cycle_anchor_and_reversal(self):
        a=make([[0,0],[1,0],[1,1],[0,1]],[(0,1),(1,2),(2,3),(3,0)])
        b=make([[1,1],[1,0],[0,0],[0,1]],[(0,1),(1,2),(2,3),(3,0)])
        r=c.compare(a,b)
        self.assertEqual(r["status"],"matched")
        np.testing.assert_allclose(r["metrics"],0.,atol=1e-8)

    def test_topology_mismatch_never_distance_zero(self):
        p=[[0,0],[1,0],[1,1],[0,1]]
        a=make(p,[(0,1),(1,2),(2,3),(3,0)])
        b=make(p,[(0,1),(1,2),(2,3)])
        r=c.compare(a,b)
        self.assertEqual(r["status"],"topology_mismatch")
        self.assertNotIn("metrics",r)

    def test_parallel_paths_and_isolate(self):
        p=[[0,0],[2,0],[1,1],[1,-1],[3,3]]
        a=make(p,[(0,1),(0,2),(2,1),(0,3),(3,1)])
        perm=[4,2,0,3,1];inv={v:i for i,v in enumerate(perm)}
        b=make([p[i] for i in perm],[(inv[u],inv[v]) for u,v in [(0,1),(0,2),(2,1),(0,3),(3,1)]])
        r=c.compare(a,b)
        self.assertEqual(r["status"],"matched")
        np.testing.assert_allclose(r["metrics"],0.,atol=1e-8)
        self.assertEqual(len(a.paths),3)

    def test_length_distortion_and_continuous_bound(self):
        a=make([[0,0],[2,0]],[(0,1)])
        b=make([[0,0],[3,0]],[(0,1)])
        r=c.compare(a,b)
        self.assertEqual(r["status"],"matched")
        np.testing.assert_allclose(r["metrics"][:,[0,1,3,4]],1.,atol=1e-8)

    def test_bottleneck_not_sum_only(self):
        pairs=c.bottleneck([[0,4],[4,5]])
        self.assertEqual(pairs,[(0,1),(1,0)])

    def test_cap_explicit(self):
        a=make([[0,0],[1,0]],[(0,1)])
        r=c.compare(a,a,node_cap=1)
        self.assertEqual(r["status"],"search_capped")
        self.assertNotIn("metrics",r)

    def test_anchored_loop(self):
        p=[[0,0],[1,0],[1,1],[0,1],[-1,0]]
        a=make(p,[(0,1),(1,2),(2,3),(3,0),(0,4)])
        perm=[4,2,3,1,0];inv={v:i for i,v in enumerate(perm)}
        b=make([p[i] for i in perm],[(inv[u],inv[v]) for u,v in [(0,1),(1,2),(2,3),(3,0),(0,4)]])
        r=c.compare(a,b)
        self.assertEqual(r["status"],"matched")
        np.testing.assert_allclose(r["metrics"],0.,atol=1e-8)

if __name__=="__main__":unittest.main()
