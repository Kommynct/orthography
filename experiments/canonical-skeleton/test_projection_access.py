import unittest
from itertools import combinations

import numpy as np

import projection_access as p


class AccessTests(unittest.TestCase):
    def test_topology_conditions(self):
        edges = [(0,1),(0,1),(1,2),(2,0),(1,3)]
        for n in range(1,6):
            for selected in combinations(range(5),n):
                links = [edges[i] for i in selected]
                vertices = set(sum(links,()))
                active = {min(vertices)}
                for _ in vertices:
                    for a,b in links:
                        if a in active or b in active:
                            active.update((a,b))
                if active!=vertices:
                    continue
                expected = dict(branch=any(sum(v in e for e in links)>=3 for v in vertices),
                                cycle=n>=len(vertices))
                for feature,ok in expected.items():
                    with self.subTest(selected=selected,feature=feature):
                        self.assertEqual(bool(p.incidence(links)[feature]),ok)
                        m = p.inv.Model()
                        x = [m.var(lo=int(i in selected),hi=int(i in selected),integer=True)
                             for i in range(5)]
                        p.condition(m,x,edges,feature)
                        y,log = p.inv.incumbent(m,np.zeros(len(m.lo)),1.)
                        self.assertEqual(log["status"],0 if ok else 2)
                        self.assertEqual(y is not None,ok)

    def test_background(self):
        z = np.zeros((6,6),bool)
        self.assertEqual(p.cavities(z),0)
        z[1:5,1:5] = True
        z[2,2] = False
        self.assertEqual(p.cavities(z),1)
        z[3,3] = False
        self.assertEqual(p.cavities(z),2)
        self.assertEqual(p.inv.sr.sk.topology(z)[1],1)
        z[1,2] = z[4,3] = False
        self.assertEqual(p.cavities(z),0)
