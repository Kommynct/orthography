import unittest
from itertools import combinations,product

import numpy as np

import joint_bound as b


class BoundTests(unittest.TestCase):
    def test_two_required_and_broken(self):
        a = np.full((2,2,151),.65)
        a[:,:,0] = .90
        a[1,1,0] = .74
        d = {(0,1):a}
        base,counts = [0,0],[2,2]
        result,cert = b.solve(d,base,counts)
        self.assertEqual((result["new"],result["width"]),(0,2))
        cert["proof"]["cuts"].pop()
        with self.assertRaises(ValueError):
            b.verify(d,base,counts,cert["proof"],cert["compatibility"])
        a[1,1,1] = .75
        result,_ = b.solve(d,base,counts)
        self.assertEqual((result["new"],result["width"]),(1,2))
        self.assertEqual(result["possible"],[True,True,False,False])
        self.assertEqual(result["core"],[(0,1)])
        a[1,1,0] = .90-b.EPS
        self.assertEqual(b.solve(d,base,counts)[0]["possible"],[False]*4)
        with self.assertRaises(ValueError):
            b.solve({},base,counts)

    def test_full_enumeration(self):
        counts = [3,2,4,2]
        base = [1,0,2,0]
        for h in range(9):
            d = {}
            for i,j in combinations(range(4),2):
                a = np.full((counts[i],counts[j],151),.5)
                for u,v in product(range(counts[i]),range(counts[j])):
                    a[u,v,:5] = [.65+.02*((h+2*i+5*j+3*u+4*v+t*t)%14) for t in range(5)]
                d[i,j] = a
            def score(x):
                return np.stack([a[x[i],x[j]] for (i,j),a in d.items()])
            y = score(base)
            costs = []
            for x in product(*(range(k) for k in counts)):
                z = score(x)
                if z.max()<y.max()-b.EPS:
                    costs.append(int(((z>.74)&(y<=.74)).sum())*5+sum(u!=v for u,v in zip(base,x)))
            _,cert = b.solve(d,base,counts)
            self.assertEqual(cert["proof"]["optimum"],min(costs,default=b.INF))
