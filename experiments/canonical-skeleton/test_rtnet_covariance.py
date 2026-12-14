import unittest
import numpy as np
from rtnet_covariance import eig,spectra,gaussian,state_statistics,score_fields,KINDS

class CovarianceTests(unittest.TestCase):
    def test_analytic(self):
        C=np.array([[2.,.7],[.7,.5]])
        q=np.array([[.3,.8],[1.,-1.]])
        mu=np.array([.2,.1]); var=np.array([.2,1.4]); g=1.5
        val,vec=eig(C)
        got=gaussian(q,mu,var,val,vec,g)
        want=[]
        for x,v in zip(q,var):
            A=g*g*C+v*np.eye(2); d=x-g*mu
            want.append(-.5*(d@np.linalg.solve(A,d)+np.linalg.slogdet(A)[1]))
        np.testing.assert_allclose(got,want,atol=1e-12)
    def test_psd(self):
        with self.assertRaises(ValueError): eig([[1,2],[2,1]])
        with self.assertRaises(ValueError): eig([[1,1],[0,1]])
    def test_orientation_ablation(self):
        C=np.array([[[1.+k,.2],[.2,1.]] for k in range(8)])
        for k,(v,V) in enumerate(spectra(C,"class")):
            np.testing.assert_allclose((V*v)@V.T,C[k],atol=1e-12)
        for k,(v,V) in enumerate(spectra(C,"mismatched")):
            np.testing.assert_allclose((V*v)@V.T,C[(k+1)%8],atol=1e-12)
        for k,(v,V) in enumerate(spectra(C,"class_trace")):
            self.assertAlmostEqual(sum(v),np.trace(C[k]))
            np.testing.assert_allclose((V*v)@V.T,np.eye(2)*np.trace(C[k])/2)
        for v,V in spectra(C,"shared"):
            np.testing.assert_allclose((V*v)@V.T,C.mean(axis=0),atol=1e-12)
        for v,V in spectra(C,"isotropic"):
            np.testing.assert_allclose((V*v)@V.T,np.eye(2)*np.trace(C.mean(axis=0))/2,atol=1e-12)
    def test_label_equivariance(self):
        rng=np.random.default_rng(11)
        a=rng.normal(size=(32,4)); labels=np.repeat(np.arange(8),4)
        m,C=state_statistics(a,labels)
        p=np.array([4,0,2,6,7,3,5,1]); n,D=state_statistics(a,p[labels])
        np.testing.assert_allclose(n[p],m)
        np.testing.assert_allclose(D[p],C)
    def test_mixture(self):
        a=np.zeros((24,28,28),np.float32); y=np.repeat(np.arange(8),3)
        for i,k in enumerate(y): a[i,3*k:3*k+2,6:22]=1
        q=np.repeat(np.repeat(a[::3],3,axis=1),3,axis=2)*.2+.4
        mean=np.full(8,.4); span=np.full(8,.8); sd=np.full(8,.03)
        z=score_fields(a,y,q,mean,span,sd,side=7)
        self.assertEqual(set(z),set(KINDS))
        for s in z.values():
            self.assertEqual(s.shape,(8,8))
            self.assertTrue(np.isfinite(s).all())
            np.testing.assert_array_equal(s.argmax(axis=1),np.arange(8))
        r=score_fields(a,y,q[::-1],mean,span,sd,side=7)
        for k in KINDS: np.testing.assert_allclose(z[k][::-1],r[k],atol=1e-10)


class FrozenControlTests(unittest.TestCase):
    def test_frozen_readout_validation(self):
        from rtnet_covariance_run import archived_fit_map,replay_fit
        rows=[{"reader_fold":r,"base_fold":b,"readout":"factorial","train_count":80,
               "design_rank":3,"parameters":[0.,0.,0.,-3.],"scale":1.}
              for r in range(5) for b in range(5)]
        fits=archived_fit_map({"fold_fits":rows})
        self.assertEqual(len(fits),25)
        self.assertIs(replay_fit(fits[1,2],80,False),fits[1,2])
        with self.assertRaises(ValueError): replay_fit(fits[1,2],81,False)
        with self.assertRaises(ValueError): replay_fit(fits[1,2],80,True)
        with self.assertRaises(ValueError): archived_fit_map({"fold_fits":rows[:-1]+rows[:1]})

    def test_parity_keeps_original_tolerance(self):
        import copy
        from rtnet_covariance_run import parity,REPLAY,METRICS
        cells={k:.5 for k in METRICS}
        cells.update(n=1000,errors=500,pairs=[{"target":i,"rival":j,"offers":125,
                     "observed_count":3,"predicted_risk":.04} for i in range(8) for j in range(8) if i!=j])
        model={**copy.deepcopy(cells),"conditions":{str(k):copy.deepcopy(cells) for k in range(4)}}
        old={"folds":25,"inclusion":{},"models":{k:copy.deepcopy(model) for k in REPLAY}}
        now=copy.deepcopy(old)
        self.assertTrue(parity(now,old)["passed"])
        now["models"][REPLAY[1]]["conditions"]["2"]["wrong_nll"]+=2e-7
        d=parity(now,old)
        self.assertFalse(d["passed"])
        self.assertEqual(d["mismatches"][0]["condition"],"2")
        self.assertEqual(d["mismatches"][0]["metric"],"wrong_nll")
        self.assertEqual(d["tolerance"],1e-7)
