import unittest
from itertools import combinations,product

import numpy as np

import scalable_joint_search as s
import portfolio_exchange as e
import whole_path_restoration as w

q=s.q

def factors(n,domain,blocked=False):
    local=[np.zeros((domain,s.D)) for _ in range(n)]
    edges={}
    for i,j in combinations(range(n),2):
        v=np.zeros((domain,domain,s.D))
        for u,k in product(range(domain),repeat=2):
            score=.90 if u==k else .60+.01*abs(u-k)
            if blocked and (i,j)==(0,1):score=.90
            v[u,k,4]=max(0.,score-.74);v[u,k,5]=int(score>.74)
            v[u,k,10:12]=v[u,k,4:6];v[u,k,12]=score;v[u,k,13]=v[u,k,4]
        edges[i,j]=v
    return s.Factors(local,edges)

class Tests(unittest.TestCase):
    def test_exact_matches_small_exhaustive(self):
        table=factors(4,4)
        expected={choice for choice in product(range(4),repeat=4) if not table.value(choice)[:12].any()}
        actual,stats=table.feasible(solution_cap=1000)
        self.assertTrue(stats["exhaustive"])
        self.assertEqual(set(actual),expected)
        self.assertEqual(len(actual),24)

    def test_eight_identity_search_and_infeasible_certificate(self):
        table=factors(8,8)
        found,stats=table.feasible(solution_cap=4)
        self.assertEqual(len(found),4)
        self.assertFalse(stats["exhaustive"])
        self.assertTrue(all(len(set(c))==8 for c in found))
        none,stats=factors(8,8,True).feasible()
        self.assertTrue(stats["exhaustive"])
        self.assertEqual(none,[])

    def test_explicit_node_cap_not_infeasibility(self):
        found,stats=factors(8,8).feasible(node_cap=1)
        self.assertEqual(found,[])
        self.assertEqual(stats["stop"],"node_cap")
        self.assertFalse(stats["exhaustive"])

    def test_optimistic_bound_never_exceeds_completion(self):
        table=factors(4,4)
        choice=np.array([[0,1,-1,-1]])
        values=s.combine(table.local[0][0],table.local[1][1])
        values=s.combine(values,table.edges[0,1][0,1])
        lower=table.lower(values[None],choice,[0,1],[2,3])[0]
        for u,v in product(range(4),repeat=2):
            self.assertTrue(np.all(lower<=table.value((0,1,u,v))+1e-12))

    def test_beam_matches_full_order_and_protection(self):
        table=factors(4,4)
        for focus in e.FOCI:
            choices=list(product(range(4),repeat=4))
            expected=min(choices,key=lambda c:(e.order(s.profile(table.value(c)),focus),c))
            found,stats=table.beam(focus,None,width=256,leaves=4)
            self.assertEqual(e.order(s.profile(table.value(found[0])),focus),
                             e.order(s.profile(table.value(expected)),focus))
        parent=s.profile(table.value((0,1,2,3)))
        found,_=table.beam("balanced",parent,width=32,leaves=32)
        self.assertTrue(found)
        self.assertTrue(all(not table.value(c)[:12].any() for c in found))

    def test_real_profile_reduction_parity_and_size_context(self):
        with s.inventory_size(2):
            self.assertEqual(q.PAIRS,((0,1),))
            options=[]
            for i,points in enumerate((([6.,12.],[18.,12.]),([8.,7.],[14.,17.]))):
                state=q.f.State(precision=q.GRID)
                state,_=state.insert(np.asarray(q.c.line(*points)),[1.1,1.1])
                z=w.materialize(state,i,1,"control")
                self.assertIn("phases",z)
                options.append([z])
            nominal,robust,_,_,_=s.r.phase_tables(options)
            table=s.Factors.measured(options,nominal,robust)
            actual=w.profile(q.group_rows(nominal,(0,0)),q.group_rows(robust,(0,0)),
                             [z[0]["record"] for z in options])
            np.testing.assert_allclose(e.coordinates(s.profile(table.value((0,0)))),
                                       e.coordinates(actual),atol=1e-9,rtol=0)
        self.assertEqual(q.N,4)
        self.assertEqual(len(q.PAIRS),6)

if __name__=="__main__":
    unittest.main()
