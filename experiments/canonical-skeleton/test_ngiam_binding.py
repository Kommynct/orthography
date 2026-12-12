import unittest
import numpy as np
from scipy.optimize import check_grad
from ngiam_binding import rank_inverse,features,direct_loss,retrieval_loss,direct_prob,retrieval_prob,DIRECT,MIX,direct_names
class BindingTests(unittest.TestCase):
    def test_rank(self):
        self.assertTrue(np.array_equal(rank_inverse([[3,1,2,5,6,4]]),[[1,2,0,5,3,4]]))
        with self.assertRaises(ValueError):rank_inverse([[1,1,2,3,4,5]])
    def test_gradients(self):
        rng=np.random.default_rng(186);n=31
        shapes=np.array([rng.choice(8,6,replace=False) for _ in range(n)])
        dist=rng.uniform(.5,2,(n,5));d=abs(np.arange(8)[:,None]-np.arange(8)[None,:])/4
        a=features(dict(target=shapes[:,0],shapes=shapes,response=rng.integers(0,8,n),
                     condition=rng.integers(0,2,n),rank=rng.integers(0,6,n),dist=dist,shuffled=dist[:,::-1]),d,False)
        for m in DIRECT+MIX:
            k=len(direct_names(m)) if m in DIRECT else 2+int(m!="retrieval_uniform")
            b=np.r_[rng.normal(size=4),np.ones(k)]
            f=(lambda x:direct_loss(a,x,m,2)) if m in DIRECT else (lambda x:retrieval_loss(a,x,m,2,d))
            self.assertLess(check_grad(lambda x:f(x)[0],lambda x:f(x)[1],b),1e-4,m)
            p=direct_prob(a,b,m,2) if m in DIRECT else retrieval_prob(a,b,m,2,d)
            self.assertTrue(np.allclose(p.sum(axis=1),1),m)
            self.assertTrue(np.all(p>0),m)
