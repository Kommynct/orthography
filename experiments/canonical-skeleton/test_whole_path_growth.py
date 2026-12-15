import unittest
import numpy as np
import whole_path_growth as n
import measured_constructive_growth as g
import phase_performance_deep as d
import scalable_joint_search as scale

class Tests(unittest.TestCase):
    def test_whole_path_single_transaction(self):
        empty=g.q.joint_empty()[0]
        strategy=n.Strategy()
        strategy.begin([[None],[None]],None,None,[])
        seen=set()
        for k in range(226001,226021):
            state,guide=strategy.activate(empty,k)
            self.assertFalse(state.region().is_empty)
            seen.add(len(state.graph.edges))
            for cp,_ in g.a.curves(state.graph):
                self.assertIsNotNone(g.x.regular_curve(cp))
        self.assertTrue(any(k>1 for k in seen))

    def test_domain_support_exact(self):
        local=[np.zeros((2,scale.D)),np.zeros((2,scale.D))]
        local[1][1,0]=1
        edges={(0,1):np.zeros((2,2,scale.D))}
        edges[0,1][1,0,4]=.1
        factors=scale.Factors(local,edges)
        self.assertEqual(n.rank_support(factors,0,0)["counts"],[1])
        self.assertEqual(n.rank_support(factors,0,1)["counts"],[0])

    def test_proposal_transform_response(self):
        p=np.array([[0,0],[1,1],[2,1],[3,0]],float)
        ref=n.perf.descriptor(n.perf.centered(p),(g.a.ID,))[0]
        scores=n.proxy_responses(p,ref,[(0,1)])
        self.assertAlmostEqual(scores[0],1.,places=6)

    def test_actual_measured_growth_budget(self):
        with scale.inventory_size(2),d.VisiblePool(count=2,fast_dp=True) as pool,d.PackedChannels(count=2,budget=256*1024**2) as scorer:
            options,proposals,attempts,trace=n.construct(g.q.joint_empty(),226001,
                scorer.measure,lambda tasks:pool.materialize(tasks,capture_errors=True))
            self.assertEqual(sum(z["slots_per_identity"] for z in trace),g.q.BIRTH_POLLS)
            self.assertEqual(len(proposals)+len(attempts),2*g.q.BIRTH_POLLS)
            self.assertTrue(all(len(block)<=g.q.BIRTH_POLLS for block in options))
            self.assertTrue(any("domain_support" in z for z in trace))
            self.assertTrue(any("domain_support" in z["record"]["constructive_guide"] for z in proposals))
            for block in options:
                for z in block:
                    for path in n.path_support(z):
                        self.assertEqual(len(path["native"]),len(g.r.PHASES)*len(g.q.sr.SIZES))
                        self.assertGreaterEqual(path["min_support"],0.)
                        self.assertLessEqual(path["min_support"],1.)

if __name__=="__main__":
    unittest.main()
