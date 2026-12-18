import unittest
from itertools import combinations

import numpy as np

import projection_attribution as p


class AttributionTests(unittest.TestCase):
    def test_lengths(self):
        L = np.array([1.,2.,3.])
        x,y = np.array([1,1,0]),np.array([0,0,1])
        for g in (np.array([.1,.6,.3]),np.full(3,.25)):
            w,mu,c = p.costs(L,g)
            self.assertAlmostEqual(c["original"]@(x-y),c["centered"]@(x-y))
            for choice in (x,y,np.ones(3)):
                self.assertAlmostEqual(w@abs(choice-g),mu+c["original"]@choice)
                self.assertAlmostEqual(c["original"]@choice,
                                       c["centered"]@choice+(1-2*mu)*(w@choice))
        np.testing.assert_array_equal(c["centered"],np.zeros(3))

    def test_open_paths(self):
        edges = [(0,1),(1,2),(2,0),(1,3),(0,1)]
        for n in range(1,6):
            for subset in combinations(range(5),n):
                counts = p.incidence([edges[i] for i in subset])
                if counts["components"]!=1:
                    continue
                m = p.Rows()
                bits = [int(i in subset) for i in range(5)]
                x = [m.var(lo=v,hi=v,integer=True) for v in bits]
                p.path_condition(m,x,edges)
                y,info = p.inv.incumbent(m,np.zeros(len(m.lo)),1.)
                expected = not counts["branch"] and not counts["cycle"]
                self.assertEqual(info["status"],0 if expected else 2)
                self.assertEqual(y is not None,expected)

    def test_one_family(self):
        nodes = np.array([[12.,8.5],[12.,15.5]])
        edge = p.inv.cc.path((0,1),[np.linspace(*nodes,4)],"control")
        ch = p.inv.cc.Chart(nodes,(edge,))
        m = p.Rows()
        x = np.array([m.var(integer=True)])
        flag = m.var(integer=True)
        p.inv.geometry(m,x,ch,flag)
        m.hi[flag] = 0.
        groups = m.families(ch)
        verify = p.direct(ch)
        self.assertEqual(verify(np.ones(1,int),"path")["failed"],["extent"])
        for omit in (None,*p.GROUPS):
            result = p.solve(m,x,m.matrix(),groups,np.zeros(1),verify,"path",0,omit)
            self.assertEqual(result["outcome"],"witness" if omit=="extent" else "infeasible")

    def test_bound_direction(self):
        a = dict(outcome="witness",lower=-.3,upper=-.2)
        b = dict(outcome="witness",lower=-.1,upper=.0)
        self.assertEqual(p.compare(a,b),"path")
        self.assertEqual(p.compare(b,a),"feature")
        self.assertEqual(p.compare(a,dict(b,lower=-.21)),"overlap")
        self.assertEqual(p.compare(a,dict(b,lower=None)),"overlap")
        self.assertEqual(p.compare(a,dict(outcome="unknown")),"unknown")
