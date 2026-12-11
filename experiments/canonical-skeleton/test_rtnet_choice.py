import unittest
import numpy as np
from rtnet_choice import *

class TestRTNetChoice(unittest.TestCase):
    def test_folds(self):
        a=np.array([4,9,2,9,1,8,4,7])
        x=balanced_folds(a,"base")
        self.assertEqual(x[0],x[6])
        self.assertEqual(x[1],x[3])
        np.testing.assert_array_equal(x,balanced_folds(a[::-1],"base")[::-1])

    def test_no_query_label(self):
        rng=np.random.default_rng(1)
        y=np.repeat(np.arange(K),4)
        a=np.eye(K)[y]+rng.normal(0,.02,(len(y),K))
        for model in REPRESENTATIONS:
            p=visual_scores(a,y,np.eye(K),model)
            self.assertEqual(p.shape,(K,K))
            if model!="permuted_kernel":
                np.testing.assert_array_equal(p.argmax(axis=1),np.arange(K))
            np.testing.assert_allclose(visual_scores(a,y,np.eye(K)[::-1],model),p[::-1])

    def test_feature_shape(self):
        a=np.zeros((2,84,84)); a[:,40:44,40:44]=1
        self.assertEqual(visual_features(a,True).shape,(2,2352))
        self.assertEqual(visual_features(a,False).shape,(2,784))

    def test_gradient_and_fit(self):
        rng=np.random.default_rng(6)
        z=rng.normal(size=(20,K))
        d=np.tile([0,0,1,1],5); s=np.tile([0,1,0,1],5)
        X=design(d,s,"factorial")
        params=np.array([.5,.2,-.1,-2.])
        p=probabilities(z,X,params,True)
        np.testing.assert_allclose(p.sum(axis=1),1)
        counts=p*100
        loss,g=loss_gradient(params,z,X,counts,True)
        np.testing.assert_allclose(g,0,atol=1e-10)
        q=params+.2
        _,g=loss_gradient(q,z,X,counts,True)
        step=1e-5
        num=[(loss_gradient(q+step*e,z,X,counts,True)[0]-
              loss_gradient(q-step*e,z,X,counts,True)[0])/(2*step) for e in np.eye(len(q))]
        np.testing.assert_allclose(g,num,atol=1e-6)
        fit=fit_readout(z,d,s,counts,"factorial")
        np.testing.assert_allclose(predict_readout(z,d,s,fit),p,atol=1e-4)

    def test_metrics(self):
        y=np.array([0,0,1,1]); r=np.array([0,1,0,1])
        p=np.full((4,K),1/K)
        m=metrics(p,y,r)
        self.assertAlmostEqual(m["full_nll"],np.log(K))
        self.assertAlmostEqual(m["wrong_nll"],np.log(K-1))
        self.assertEqual(m["errors"],2)
        self.assertEqual(m["worst_observed_pair"]["observed_risk"],.5)
        self.assertAlmostEqual(m["worst_observed_pair"]["predicted_risk"],1/K)
        rep=repeat_consistency(p,p,y,r,r)
        self.assertEqual(rep["observed_agreement"],1.)
        self.assertAlmostEqual(rep["predicted_independent_agreement"],1/K)
