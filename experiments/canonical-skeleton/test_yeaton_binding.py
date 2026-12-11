import unittest
import numpy as np
from yeaton_binding import (response_code,design,fit,likelihood,IDENTITIES,I,R,DIAG,recovery)
from yeaton_binding_run import metrics

class BindingTests(unittest.TestCase):
    def test_domain(self):
        self.assertEqual([response_code(v) for v in ("b"," B ","","  ","BC","4","é","ß")],
                         [1,1,27,27,26,28,28,28])
    def setUp(self):
        rng=np.random.default_rng(7)
        self.cells=[("1A","fixPre","".join(rng.choice(list(IDENTITIES),5,replace=False)),j,0)
                    for _ in range(30) for j in range(5)]
        self.data=design(self.cells)
        self.Q=np.full((1,I,R),.3/R)
        self.Q[:,np.arange(I),DIAG]+=.7
    def test_probability(self):
        p,l=likelihood(self.data,"simple",self.Q,np.array([.2]),True)
        self.assertTrue(np.allclose(p.sum(axis=1),1))
        self.assertTrue(np.allclose(l.sum(axis=1),.2))
        self.assertTrue(np.all(l<=p))
    def test_recovery(self):
        p=likelihood(self.data,"simple",self.Q,np.array([.2]))
        counts=np.array([np.random.default_rng(i).multinomial(200,v) for i,v in enumerate(p)])
        _,g,_=fit(self.data,counts,"simple")
        self.assertLess(abs(g[0]-.2),.035)
    def test_zero_information(self):
        q=np.full_like(self.Q,1/R)
        self.assertTrue(np.allclose(likelihood(self.data,"simple",q,np.array([.1])),
                                    likelihood(self.data,"simple",q,np.array([.9]))))
    def test_categories(self):
        p=likelihood(self.data,"simple",self.Q,np.array([.2]))
        letters,j,*_=self.data
        r=DIAG[letters[np.arange(len(j)),j]].copy()
        r[:3]=[26,27,28]
        out=metrics(p,letters,j,r)
        self.assertAlmostEqual(sum(v["observed"] for v in out["categories"].values()),1)
        self.assertAlmostEqual(sum(v["predicted"] for v in out["categories"].values()),1)
