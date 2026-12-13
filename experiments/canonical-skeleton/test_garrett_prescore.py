import unittest
import numpy as np
from garrett_prescore import load_prior,mapping_from_labels,split,gram,competition

class Prescore(unittest.TestCase):
    def test_pins_and_split(self):
        _,x,_,_=load_prior()
        m={0:"arabic",1:"chinese",2:"thai",3:"dots"}
        a,held,counts=split(x,m)
        self.assertEqual(len(a["split"]),114804)
        self.assertEqual(len(counts),4)
        self.assertFalse(set(x[a["split"]==1,1])&set(x[a["split"]==3,1]))
        self.assertFalse(set(a["family"][a["split"]==1])&set(a["family"][a["split"]==3]))
        self.assertTrue(np.all(a["family"][a["split"]==3]==3))
        self.assertTrue(np.all(a["split"][a["family"]==1]==0))
        self.assertTrue(held)

    def test_mapping(self):
        self.assertEqual(mapping_from_labels({0:["eng"],1:["chi"],2:["thai"],3:["dot"]}),{0:"arabic",1:"chinese",2:"thai",3:"dots"})
        with self.assertRaises(ValueError):
            mapping_from_labels({0:["unverified"],1:["chi"],2:["thai"],3:["dot"]})

    def test_gaussian_basis(self):
        x=np.random.default_rng(1).normal(size=(9,12))
        d=((x[:,None]-x[None,:])**2).sum(axis=2)
        g,L=gram(d)
        np.testing.assert_allclose(L@L.T,g,atol=1e-10)
        z=np.random.default_rng(2).normal(size=(512,9))
        p=competition(d,z,grid=np.array([0.,.2,100.]))
        self.assertEqual(p.shape,(2,3,9,9))
        np.testing.assert_allclose(p.sum(-1),1)
        self.assertTrue(np.all(np.diagonal(p[:,2],axis1=-2,axis2=-1)>.98))
