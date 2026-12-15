import itertools
import random
import unittest
from fractions import Fraction as F
import structural_identity_orbits as s

class Tests(unittest.TestCase):
    def test_general_affine_and_inverse(self):
        g=s.graph([(0,0),(4,0),(6,3),(3,7),(1,4),(3,2)],
                  [(0,1),(1,2),(2,3),(3,4),(4,0),(0,5)])
        for M in (((2,3),(-1,1)),((-2,1),(3,4)),((F(1,10**12),0),(0,10**12))):
            t=(F(2,7),-19)
            q=s.transformed(g,M,t)
            a,b=s.canonical(g),s.canonical(q)
            self.assertEqual(a.key,b.key)
            self.assertTrue(s.witness(a,b)["equivalent"])
            z=s.transformed(q,((1,2),(0,-1)),(7,5))
            self.assertEqual(a.key,s.canonical(z).key)

    def test_subdivision_and_order_invariance(self):
        a=s.graph([(0,0),(4,0),(4,4)],[(0,1),(1,2)])
        b=s.graph([(4,4),(2,0),(0,0),(4,0),(4,2)],[(2,1),(1,3),(3,4),(4,0)])
        self.assertEqual(s.canonical(a).key,s.canonical(b).key)
        self.assertTrue(s.witness(s.canonical(a),s.canonical(b))["equivalent"])

    def test_rank_zero_and_collinear_gaps(self):
        a=s.canonical(s.graph([(0,0)],[]));b=s.canonical(s.graph([(18,-3)],[]))
        self.assertTrue(s.witness(a,b)["equivalent"])
        g=s.graph([(0,0),(2,0),(3,0),(5,0)],[(0,1),(2,3)])
        q=s.transformed(g,((0,3),(-2,4)),(2,-8))
        self.assertTrue(s.witness(s.canonical(g),s.canonical(q))["equivalent"])
        h=s.graph([(0,0),(2,0),(4,0),(6,0)],[(0,1),(2,3)])
        self.assertNotEqual(s.canonical(g).key,s.canonical(h).key)
        self.assertNotEqual(a.key,s.canonical(g).key)

    def test_same_topology_non_affine(self):
        g=s.graph([(0,0),(2,1),(3,4),(7,3)],[(0,1),(1,2),(2,3)])
        h=s.graph([(0,0),(2,1),(3,4),(8,3)],g.edges)
        self.assertFalse(s.witness(s.canonical(g),s.canonical(h))["equivalent"])

    def test_incidence_and_invalid_embedding(self):
        p=[(0,0),(4,0),(5,2),(0,3)]
        a=s.graph(p,[(0,1),(1,2),(2,3),(3,0)])
        b=s.graph(p,[(0,1),(1,2),(2,3)])
        self.assertNotEqual(s.canonical(a).key,s.canonical(b).key)
        for p,e in [([(0,0),(4,4),(0,4),(4,0)],[(0,1),(2,3)]),
                    ([(0,0),(2,0),(4,0)],[(0,2)]),
                    ([(0,0),(2,0),(4,0)],[(0,1),(0,2)])]:
            with self.assertRaises(ValueError):s.graph(p,e)
        with self.assertRaises(TypeError):s.graph([(0.,0),(1,0)],[(0,1)])

    def test_clique_matches_bruteforce(self):
        rng=random.Random(125)
        for n in range(1,11):
            for _ in range(12):
                adj=[0]*n
                for i,j in itertools.combinations(range(n),2):
                    if rng.random()<.5:adj[i]|=1<<j;adj[j]|=1<<i
                domain=rng.randrange(1<<n)
                answer=s.maximum_clique(adj,domain)
                brute=max(len(c) for k in range(n+1) for c in itertools.combinations(range(n),k)
                    if all(domain&(1<<i) for i in c) and all(adj[i]&(1<<j) for i,j in itertools.combinations(c,2)))
                self.assertTrue(answer["exhaustive"])
                self.assertEqual(answer["size"],brute)
        adj=[6,5,3]
        row=s.maximum_clique(adj,node_cap=1)
        self.assertFalse(row["exhaustive"]);self.assertEqual(row["upper_bound"],3)

if __name__=="__main__":unittest.main()
