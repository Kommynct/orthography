import csv
import io
import unittest
from unittest.mock import patch

import numpy as np
from scipy.special import logsumexp

from garrett_competition import (MODELS, STARTS, BOUNDS, load_frozen, decode_choices, design_features,
    fit_counts, log_prob, make_held_predictions, selected_rows, outcomes)
from garrett_evaluate import metrics, paired_bootstrap, admission

class Competition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.j,cls.x,cls.a,cls.mapping=load_frozen()

    def test_frozen_split(self):
        a=self.a
        self.assertEqual(len(selected_rows(a,(1,))),36266)
        self.assertEqual(len(selected_rows(a,(2,3,4))),40948)
        with self.assertRaises(ValueError):
            selected_rows(a,(1,3))
        self.assertFalse(set(self.x[a["split"]==1,1])&set(self.x[a["split"]==3,1]))
        self.assertFalse(set(a["family"][a["split"]==1])&set(a["family"][a["split"]==3]))

    def test_authorized_choice_only(self):
        header=["Response","Accuracy","unused"]
        raw=b"Response,Accuracy,unused\n3,1,never\nUNAUTHORIZED,UNAUTHORIZED,never\n666,NA,never\n4,0,never\n"
        mask=np.array([True,False,True,True])
        t=np.array([2,0,0,0])
        np.testing.assert_array_equal(decode_choices(raw,header,mask,t,True),[2,-2,-1,3])
        np.testing.assert_array_equal(decode_choices(raw,header,mask,t,False),[2,-2,-1,3])
        with self.assertRaises(ValueError):
            decode_choices(raw,header,np.ones(4,dtype=bool),t,True)
        with self.assertRaises(ValueError):
            decode_choices(raw,header,mask,np.zeros(4,dtype=int),True)
        # Development accuracy is never interpreted.
        np.testing.assert_array_equal(decode_choices(b"Response,Accuracy,unused\n2,INVALID,x\n",
                                                      header,np.array([True]),np.array([1]),False),[1])

    def test_preflight_failure_never_decodes(self):
        report={"human_outcome_values_read":False}
        with (patch("garrett_competition.verify_file",side_effect=ValueError("synthetic")),
              patch("garrett_competition.decode_choices") as decode):
            with self.assertRaises(ValueError):
                outcomes(self.j,self.x,self.a,self.mapping,(1,),report)
        decode.assert_not_called()
        self.assertFalse(report["human_outcome_values_read"])
        self.assertEqual(report["source_files_expected"],31)
        self.assertEqual(report["source_files_verified"],0)
        self.assertEqual(len(report["source_errors"]),31)
        self.assertEqual(report["attempted_outcome_files"],[])

    def test_counts_seal(self):
        a=self.a
        y=np.full(len(a["split"]),-2,dtype=np.int8)
        y[a["split"]==1]=a["target"][a["split"]==1]
        z,n=fit_counts(a,y)
        self.assertEqual(n.sum(),36266)
        self.assertTrue(np.all(n>=0))
        y[np.flatnonzero(a["split"]==3)[0]]=0
        with self.assertRaises(ValueError):
            fit_counts(a,y)

    def test_models_and_grid(self):
        a=self.a
        features=np.array([[0,0,1,0.],[2,1,0,1.],[3,2,0,100000.]])
        theta=(-5.,0.,0.)
        for m in range(len(MODELS)):
            lp,b=log_prob(m,theta,features,a)
            np.testing.assert_allclose(logsumexp(lp,axis=1),0,atol=1e-10)
            if m<3:
                np.testing.assert_allclose(np.exp(lp[0]),np.full(9,1/9))
            else:
                g=1 if m==3 else 0
                np.testing.assert_allclose(np.exp(lp[0]),a["competition"][0,g,0,0])
                np.testing.assert_allclose(np.exp(lp[2]),a["competition"][2,g,-1,2])
                self.assertEqual(b["above_maximum"],1)
        m=3
        h=np.sqrt(a["grid"][7]*a["grid"][8])
        z=np.array([[0,3,0,2*h/np.exp(theta[0])]])
        lp,_=log_prob(m,theta,z,a)
        np.testing.assert_allclose(np.exp(lp[0]),.5*(a["competition"][0,1,7,3]+a["competition"][0,1,8,3]),atol=1e-12)
        with self.assertRaises(ValueError):
            log_prob(0,(6.,0.,0.),features,a)

    def test_prediction_complete(self):
        ids,p,diag=make_held_predictions(self.a,np.tile([-6.,0.,.05],(5,1)))
        self.assertEqual(p.shape,(5,40948,9))
        self.assertEqual(len(diag),5)
        self.assertFalse(np.any(self.a["split"][ids]==1))
        self.assertTrue(np.isfinite(p).all())

    def test_metrics_and_bootstrap(self):
        t=np.tile(np.arange(9),2)
        y=t.copy()
        y[0]=1
        prob=np.full((18,9),.01)
        prob[np.arange(18),t]=.92
        r=metrics(np.log(prob),y,t,np.zeros(18,dtype=int))
        self.assertEqual(len(r["directed_cells"]),72)
        self.assertAlmostEqual(r["observed_wrong_risk"],1/18)
        self.assertAlmostEqual(r["predicted_wrong_risk"],.08)
        self.assertAlmostEqual(r["worst_directed_absolute_error"],.49)
        loss=np.tile(np.ones(18),(5,1))
        loss[4]=.75
        b=paired_bootstrap(loss,np.repeat([0,1],9))
        self.assertEqual(b[MODELS[0]]["ci95"],[-.25,-.25])

    def test_admission_requires_all(self):
        def s():
            models={m:{"nll":1.,"severe_top8_hits":2,"mean_directed_absolute_error":.2,
                       "worst_directed_absolute_error":.4} for m in MODELS}
            models[MODELS[4]]={"nll":.8,"severe_top8_hits":3,"mean_directed_absolute_error":.1,
                               "worst_directed_absolute_error":.3}
            return {"models":models,"paired_reader_bootstrap":{m:{"ci95":[-.3,-.1]} for m in MODELS[:4]}}
        q={str(k):s() for k in (2,3,4)}
        self.assertTrue(admission(q)[1])
        q["3"]["models"][MODELS[4]]["severe_top8_hits"]=1
        self.assertFalse(admission(q)[1])
