import itertools
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import response_audit as a


class AuditTests(unittest.TestCase):
    def test_additive_and_cross_block(self):
        x = np.array([0,1,-1,2,-2,3,-3,4,-4])
        y = np.broadcast_to((64+x[:,None]+2*x[None,:])/128,(6,1,9,9)).transpose(0,2,3,1).copy()
        jac,estimate,mixed = a.central(y)
        np.testing.assert_array_equal(estimate,y)
        self.assertFalse(mixed.any())
        np.testing.assert_array_equal(jac[1],np.array([1,2,3,4,0,0,0,0,2,4,6,8,0,0,0,0])/128)
        y[2,3,1,0] += .125
        _,new,mixed = a.central(y)
        np.testing.assert_array_equal(estimate,new)
        self.assertEqual(mixed.max(),.125)

    def test_conflicting_and_jointly_attainable(self):
        x = np.array(list(itertools.product(range(2), repeat=4)))
        y = np.full((6,2,2,2),.5)
        y[0,0] = .875
        y[1,1] = .875
        p,b,k = a.domain(y,x)
        self.assertTrue((p.min(0)==.5).all())
        self.assertTrue((p.max(1)==.875).all())
        self.assertTrue((k.sum(1)==2).all())
        self.assertEqual(b.sum(1)[0]*100,27*a.DEN)
        a.independently_verify(y,x,p.max(1),b.sum(1),k.sum(1))
        y[1,1] = .5
        p,b,k = a.domain(y,x)
        self.assertEqual((k.sum(1)==0).sum(),8)

    def test_bad_coverage_and_nonfinite(self):
        with TemporaryDirectory() as d:
            f = Path(d)/"test.npz"
            keys = [[i,j,0,0] for i,j in a.PAIRS]
            for ids,v in ((keys[:-1],.5),(keys[::-1],.5),(keys,np.nan)):
                np.savez(f,keys=ids,values=np.full((6,151),v),reverse=np.zeros((6,151),bool),
                         transform=np.zeros((6,151),int))
                with self.assertRaises(ValueError):
                    a.table(f)
        with self.assertRaises(ValueError):
            a.parity(np.array([.74]),np.array([.74000001]))

    def test_normalization_and_directions(self):
        check = a.rows(5)
        self.assertEqual(check,[r for r in a.rows(9) if max(r[3:])<5])
        self.assertEqual(len(set(map(tuple,check))),906)
        y = np.full((6,9,9,1),.875)
        w = np.zeros_like(y,int)
        w[0,1,0] = 1
        r = np.zeros_like(y,bool)
        r[0,2,0] = True
        z = a.model(np.repeat(y,151,3),np.repeat(w,151,3),np.repeat(r,151,3),
                    np.repeat(y,151,3),np.zeros((6,9,9,151)),[(1,1,False,0),(2,2,False,0)])
        self.assertEqual(z["single"]["normalized_switch"],151)
        self.assertEqual(z["single"]["index_switch"],302)
