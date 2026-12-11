import math
import unittest
from types import SimpleNamespace
import numpy as np
import absolute_risk_reliability as a
import task_fusion_v1 as v1

class ReliabilityTests(unittest.TestCase):
    def test_zero_closed_form(self):
        for m in (1,499,1260):
            for n in (1,26,45,500):
                lo,hi=a.interval(0,n,m)
                self.assertEqual(lo,0)
                self.assertAlmostEqual(hi,1-(.05/(2*m))**(1/n))
    def test_endpoint_symmetry(self):
        for k in (0,1,9,25,26):
            lo,hi=a.interval(k,26,499)
            l,h=a.interval(26-k,26,499)
            self.assertAlmostEqual(lo,1-h)
            self.assertAlmostEqual(hi,1-l)
    def test_interval_inversion(self):
        x=9/26;lo,hi=a.interval(9,26,499)
        self.assertLess(lo,x);self.assertGreater(hi,x)
        for p in (lo,hi):
            self.assertAlmostEqual(26*a.kl(x,p),math.log(2*499/.05),places=10)
    def test_more_support_and_multiplicity(self):
        self.assertLess(a.interval(0,100,499)[1],a.interval(0,50,499)[1])
        self.assertGreater(a.interval(0,50,499)[1],a.interval(0,50,1)[1])
        for level in a.LEVELS:
            n=a.required_zero_support(1260,level)
            self.assertLessEqual(a.interval(0,n,1260)[1],level)
            self.assertGreater(a.interval(0,n-1,1260)[1],level)
    def test_disjoint_split_and_support(self):
        n=np.ones((10,12),dtype=int)
        k=np.zeros_like(n);k[:,0]=1
        p=np.arange(10)
        r=a.split_summary(n,k,p[:5],p[5:])
        self.assertTrue(r["top1_agree"]);self.assertEqual(r["eligible"],12)
        self.assertIsNone(r["top10"])
        self.assertEqual(r["a_to_b"]["risk"],1.)
        with self.assertRaises(ValueError):a.split_summary(n,k,p[:5],p[4:9])
        n[0,0]=0;k[0,0]=0
        r=a.split_summary(n,k,p[:5],p[5:])
        self.assertEqual(r["eligible"],11)
        self.assertIsNone(r["top1_agree"])
    def test_count_offer_permutation(self):
        episodes=[v1.Episode(r,i,(0,1,2),tuple(int(j==(i+1)%3) for j in range(3)),1) for r in range(2) for i in range(3)]
        other=[v1.Episode(ep.reader,ep.target,ep.offered[::-1],ep.counts[::-1],1) for ep in episodes]
        kwargs={"labels":("a","b","c"),"readers":2}
        x=a.counts_by_reader(SimpleNamespace(episodes=episodes,**kwargs))
        y=a.counts_by_reader(SimpleNamespace(episodes=other,**kwargs))
        for u,v in zip(x,y):np.testing.assert_array_equal(u,v)
        self.assertEqual(x[0].sum(),18);self.assertEqual(x[1].sum(),6)
        with self.assertRaises(ValueError):a.counts_by_reader(SimpleNamespace(episodes=episodes+episodes[:1],**kwargs))
    def test_invalid(self):
        for k,n,m in ((1,0,1),(-1,10,1),(11,10,1),(0,1,0)):
            with self.assertRaises(ValueError):a.interval(k,n,m)

if __name__=="__main__":unittest.main()
