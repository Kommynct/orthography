import unittest
import numpy as np
from aligned_choice import K,CATEGORIES,MODELS,folds,grid,fit,response_values,score,probabilities,bootstrap

class Choice(unittest.TestCase):
    def test_response(self):
        self.assertEqual(response_values([{"object_response":CATEGORIES[0]}]+[{"object_response":x} for x in ("","NaN","nan","NA","na")],range(6)).tolist(),[0]+[K]*5)
        with self.assertRaises(ValueError):response_values([{"object_response":"unknown"}],[0])

    def test_fold_separation(self):
        d=np.array([(domain,group,domain*2*K+part*K+c,c) for domain in range(3)
                    for group in range(2) for part in range(2) for c in range(K)])
        proto=np.tile(np.repeat([True,False],K),3)
        seen=np.zeros(len(d),int)
        for family,parity,tr,te in folds(d,proto):
            self.assertTrue(np.all(~proto[d[tr,2]]))
            self.assertFalse(set(d[tr,2])&set(d[te,2]))
            self.assertFalse(set(d[tr,1]%2)&set(d[te,1]%2))
            seen[te]+=1
        np.testing.assert_array_equal(seen,1)

    def test_calibration(self):
        d=np.ones((K,K));np.fill_diagonal(d,0)
        p,fit_info=fit(grid(d),np.arange(K),np.arange(K))
        self.assertLess(fit_info["selected_choice_training_nll"],.01)
        self.assertTrue(np.allclose(p.sum(axis=1),1))

    def test_missing_separate(self):
        target=np.arange(K)
        y=target.copy();y[0]=K;y[1]=2
        p=np.full((K,K+1),1/(K+1))
        m,_,_,w=score(y,p,target)
        self.assertEqual(m["wrong_responses"],1)
        self.assertEqual(m["missing_response_fields"],1)
        self.assertEqual(int(w.sum()),1)
        self.assertAlmostEqual(m["wrong_choice_nll"],np.log(K-1))

    def test_priors(self):
        d=np.array([(0,0,c,c) for c in range(K)]+[(2,1,c,c) for c in range(K)])
        ds={name+"_from_shape":np.eye(K) for name in MODELS[:3]}
        p,info=probabilities(ds,d,0,np.arange(K),np.arange(K,2*K),np.arange(K))
        self.assertEqual(p.shape,(len(MODELS),K,K+1))
        np.testing.assert_allclose(p.sum(axis=2),1)
        self.assertGreater(info["target_prior"][0][0],info["target_prior"][0][1])

    def test_bootstrap_paired(self):
        a=np.ones((len(MODELS),20));b=a.copy();w=np.ones(20,bool);g=np.repeat(np.arange(4),5)
        q=bootstrap(a,b,w,g)
        self.assertEqual(q["dinov2"]["full"],[0.,0.])
        self.assertEqual(q["dinov2"]["wrong"],[0.,0.])
