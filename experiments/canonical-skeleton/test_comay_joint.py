import unittest
import json
import tempfile
from pathlib import Path
import numpy as np
from comay_joint import (first_p,sample,remaining,retrieval,second_prob,recovery,
                         conditional_table,auc,metrics,load_size,compare,MODELS,json_scalar)

class JointTests(unittest.TestCase):
    def test_first_and_second_chance(self):
        for k in (4,12):
            self.assertAlmostEqual(float(first_p(0,k)),1/k,places=10)
            a,z=remaining(0,sample(k,16,186))
            for rho in (0,1,4):
                self.assertAlmostEqual(second_prob(a,z,rho),1/(k-1),delta=.008)

    def test_selected_choice_vs_counterfactual(self):
        a=np.array([[2.,1.,0.],[0.,3.,1.]])
        z=np.array([[-3.,4.,0.],[5.,-3.,0.]])
        actual,scores,cf=retrieval(a,z,1.)
        np.testing.assert_array_equal(actual,[False,True])
        np.testing.assert_array_equal(cf,[True,False])
        self.assertTrue(np.all(scores["clean_chosen"]<scores["clean_max"]))
        actual0,s0,cf0=retrieval(a,z,0.)
        np.testing.assert_array_equal(actual0,cf0)
        np.testing.assert_allclose(s0["clean_chosen"],s0["clean_max"])
        t=conditional_table(actual,scores["clean_chosen"],np.array([-2.,0.,2.]))
        self.assertAlmostEqual(t.sum(),1)
        self.assertTrue(np.all(t>0))
        self.assertAlmostEqual(auc(np.ones((2,4))),.5)

    def test_recovery(self):
        for k in (4,12):
            self.assertIn(recovery(k)["recovered"],(.75,1.,1.5))

    def test_source_normalization_and_failure(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"data.csv"
            rows=["nsubj,trial,stimDiff,correct,correct2,Confidence"]
            for r in range(18):
                rows += [f"{r},1,0.9,TRUE,NA,NA",f"{r},2,0.9,FALSE,TRUE,4",f"{r},3,0.9,FALSE,FALSE,1"]
            path.write_text("\n".join(rows)+"\n")
            g,a=load_size(path)
            self.assertEqual(a["rows"],54)
            self.assertEqual(len(g),18)
            self.assertEqual(g[0]["counts"].tolist(),[1,1,0,0,0,0,0,0,1])
            path.write_text("\n".join(rows).replace("TRUE,NA,NA","TRUE,TRUE,1",1)+"\n")
            with self.assertRaises(ValueError):
                load_size(path)

    def test_serialization(self):
        self.assertEqual(json.loads(json.dumps({'passed':np.bool_(True),'n':np.int64(3)},default=json_scalar,allow_nan=False)),{'passed':True,'n':3})
        with self.assertRaises(ValueError):
            json.dumps(np.float32(np.nan),default=json_scalar,allow_nan=False)

    def test_joint_metrics(self):
        y=np.array([[40,4,5,6,7,8,9,10,11]])
        p=y/y.sum(axis=1,keepdims=True)
        m=metrics(y,p)
        self.assertAlmostEqual(m["max_joint_cell_error"],0.)
        self.assertAlmostEqual(m["confidence_marginal_mae"],0.)
        self.assertAlmostEqual(m["second_accuracy_observed"],m["second_accuracy_predicted"])
        self.assertAlmostEqual(m["actual_confidence_auc"],m["predicted_actual_confidence_auc"])

if __name__=="__main__":
    unittest.main()
