import unittest
import numpy as np
from contour_dat_design import similarity_signals
from contour_learning_prescore import local_cosine, sequential_weights, score_condition


class ContourPrescoreTest(unittest.TestCase):
    def test_explicit_similarity_abbreviation(self):
        self.assertEqual(similarity_signals("High sim condition"),["high"])
        self.assertEqual(similarity_signals("Low sim. condition"),["low"])
        self.assertEqual(similarity_signals("Condition 1"),[])
        self.assertEqual(similarity_signals("High group condition"),[])

    def test_context_weights(self):
        local=np.zeros((3,3,4),np.float32)
        local[1,0]=[1,-1,1,-1]
        local[2,1]=[1,-1,1,-1]
        w=sequential_weights(local,np.array([0,1,2]),np.array([0,0,1]))
        np.testing.assert_allclose(w[0],.25)
        self.assertGreater(w[1,0],w[1,1])
        self.assertLess(w[2,0],w[2,1])
        np.testing.assert_allclose(w.sum(axis=1),1)
        np.testing.assert_array_equal(w[:2],sequential_weights(local,np.array([0,1]),np.array([0,0])))

    def test_uniform_local_matches_adaptive_for_uniform_regions(self):
        e=np.eye(3,dtype=np.float32)
        local=local_cosine(np.repeat(e[:,None,:],16,axis=1))
        group=np.zeros((336,10),np.int32)
        group[:,2]=np.arange(336)
        group[:,4]=group[:,5]=np.arange(336)%3
        group[288:,6]=1
        group[:,7:10]=[0,1,2]
        s=score_condition(e,e,local,group)
        self.assertEqual(s.shape,(48,3,5))
        np.testing.assert_allclose(s[:,:,3],s[:,:,4],atol=1e-6)
        np.testing.assert_allclose(s[:,:,0],s[:,:,1])
        np.testing.assert_allclose(s[:,:,1],s[:,:,2])

    def test_no_other_test_exposure(self):
        e=np.eye(3,dtype=np.float32)
        local=local_cosine(np.repeat(e[:,None,:],16,axis=1))
        group=np.zeros((336,10),np.int32)
        group[:,2]=np.arange(336)
        group[:,4]=group[:,5]=np.arange(336)%3
        group[288:,6]=1
        group[:,7:10]=[0,1,2]
        a=score_condition(e,e,local,group)
        group[288,4]=2
        b=score_condition(e,e,local,group)
        np.testing.assert_array_equal(a[1:],b[1:])
