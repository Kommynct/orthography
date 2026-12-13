import unittest
from unittest.mock import patch
import numpy as np
from scipy.special import logsumexp
from karami_conjunction import features, logprobs, loss_grad, fit, freeze, target, SIGNED
from karami_calibration import load_certified, development_mask, decode_selected, development_choices, certify_accuracy_encoding

class Models(unittest.TestCase):
    def fixture(self):
        rng=np.random.default_rng(42)
        a=np.zeros((512,11),dtype=np.int64)
        a[:,0]=rng.integers(1,3,len(a))
        a[:,6:8]=rng.integers(0,6,(len(a),2))
        a[:,9]=rng.integers(0,4000,len(a))
        a[:,3]=6
        return a

    def test_certified_replay(self):
        a,sc,_,_=load_certified()
        self.assertEqual(int(development_mask(a).sum()),74700)
        self.assertEqual(int((~development_mask(a)).sum()),69156)
        np.testing.assert_array_equal(sc[:,a[:,3]==6],np.broadcast_to(a[a[:,3]==6,9],(3,int((a[:,3]==6).sum()))))

    def test_nested_and_normalized(self):
        a=self.fixture()
        rng=np.random.default_rng(1)
        b=rng.normal(0,1,16)
        f0=features(a,a[:,9],False)
        f1=features(a,a[:,9],True)
        np.testing.assert_array_equal(f0,f1[:,:,:16])
        lp=logprobs(f0,b)
        np.testing.assert_allclose(lp,logprobs(f1,np.r_[b,np.zeros(12)]),rtol=0,atol=1e-12)
        np.testing.assert_allclose(logsumexp(lp,axis=1),0,rtol=0,atol=1e-12)
        p=np.exp(lp)
        np.testing.assert_allclose(p[:,0]*p[:,3],p[:,1]*p[:,2],rtol=1e-10,atol=1e-12)

    def test_features_exact(self):
        a=np.zeros((1,11),dtype=np.int64);a[0,0]=2;a[0,6:8]=[1,5];a[0,9]=144
        g=np.log(2.)
        f=features(a,a[:,9],True)[0]
        np.testing.assert_allclose(f[3,:8],[1,-2,g,-2*g,1,-2,g,-2*g])
        np.testing.assert_allclose(f[3,8:16],[1,3,g,3*g,1,3,g,3*g])
        np.testing.assert_allclose(f[3,16:24],[-6,-6*g,-6,-6*g,6,6*g,6,6*g])
        np.testing.assert_allclose(f[:,24],[-1,1,1,-1])
        self.assertEqual(int(target(a)[0]),2)

    def test_gradient(self):
        a=self.fixture()[:40]
        rng=np.random.default_rng(2)
        y=rng.integers(0,4,len(a))
        for m,p in ((False,16),(True,28)):
            f=features(a,a[:,9],m)
            b=rng.normal(0,.2,p)
            _,grad=loss_grad(b,f,y)
            for k in range(p):
                delta=np.zeros(p);delta[k]=1e-6
                num=(loss_grad(b+delta,f,y)[0]-loss_grad(b-delta,f,y)[0])/(2e-6)
                self.assertAlmostEqual(num,grad[k],places=6)

    def test_fit_and_freeze(self):
        a=self.fixture()
        rng=np.random.default_rng(3)
        b=np.zeros(28);b[1]=.4;b[9]=.4;b[24]=.9
        p=np.exp(logprobs(features(a,a[:,9],True),b))
        y=np.array([rng.choice(4,p=r) for r in p])
        b0,m0=fit(a,a[:,9],y,False)
        b1,m1=fit(a,a[:,9],y,True,np.r_[b0,np.zeros(12)])
        self.assertLess(m1["objective"],m0["objective"])
        sc=np.stack([a[:,9],a[:,9],a[:,9]+144])
        lp=freeze(a,sc,(b0,b1))
        self.assertEqual(lp.shape,(3,2,len(a),4))
        np.testing.assert_array_equal(lp[0],lp[1])
        np.testing.assert_allclose(logsumexp(lp,axis=-1),0,atol=1e-12)

    def test_accuracy_encoding_source_pin(self):
        self.assertTrue(certify_accuracy_encoding())

    def test_response_decode(self):
        np.testing.assert_array_equal(decode_selected(np.array([[0,1],[2,0],[np.nan,np.nan]]),np.array([0,1,3])),[0,2,-1])
        for bad in ([[4,2]],[[0,2]],[[0,0]],[[1,2]],[[1,1]],[[np.nan,2]]):
            with self.assertRaises(ValueError):
                decode_selected(np.array(bad),np.array([0]))

    def test_development_isolation(self):
        a=np.zeros((8,11),dtype=np.int64)
        a[:,0]=[1]*4+[2]*4
        a[:,1]=[0,1,2,3]*2
        a[:,3]=[6,6,5,7]*2
        a[:,8]=[0,1,0,0]*2
        # All nonauthorized rows poison the decoder if accidentally selected.
        raw=np.full((4,7),999.)
        raw[0,5:7]=[0,1]
        cells=np.empty((1,2),dtype=object)
        class Guard:
            def __len__(self): return 4
            def __getitem__(self,idx):
                rows,cols=idx
                np.testing.assert_array_equal(rows,[0])
                assert cols==slice(5,7)
                return raw[idx]
        cells[0,0]=Guard();cells[0,1]=Guard()
        report={"human_outcome_values_read":False,"exposed_experiments":[],"selected_development_opportunities":0}
        with patch("karami_calibration.DEV_COUNTS",{1:1,2:1}):
            y=development_choices({"MainChoiceData":cells},a,report)
        np.testing.assert_array_equal(y,[0,0])
        self.assertEqual(report["selected_development_opportunities"],2)
        self.assertEqual(report["exposed_experiments"],[1,2])
