import unittest
from unittest.mock import patch
import numpy as np
from karami_response_audit import failed_pin, selector, summarize, audit_choices, N
from karami_calibration import load_certified

class Audit(unittest.TestCase):
    def test_exposure_pin_and_selector(self):
        failed_pin()
        a,_,_,_=load_certified()
        rows=selector(a)
        self.assertEqual(len(rows),N)
        self.assertTrue(np.all(rows[:,0]==1))
        self.assertTrue(np.all(rows[:,3]==6))
        self.assertTrue(np.all(rows[:,8]==0))

    def test_diagnostic_table(self):
        v=np.array([[0,1],[2,2],[1,1],[3,0],[np.nan,np.nan],[2,7]])
        t=np.array([0,1,2,3,0,2])
        j=summarize(v,t)
        self.assertEqual(j["rows"],6)
        self.assertEqual(j["choice_counts"],[1,1,2,1,1,0])
        self.assertEqual(j["accuracy_counts"],[1,2,1,1,1])
        x=j["diagnostic_agreement"]["source_code"]["documented_1_correct_2_incorrect"]
        self.assertEqual(x,{"supported":3,"agree":2,"disagree":1,"unsupported":3})
        x=j["diagnostic_agreement"]["swap_two_bits"]["documented_1_correct_2_incorrect"]
        self.assertEqual(x,{"supported":3,"agree":2,"disagree":1,"unsupported":3})

    def test_guarded_exposure_only(self):
        a=np.zeros((6,11),dtype=np.int64)
        a[:,0]=[1,1,1,1,2,2]
        a[:,1]=[0,1,2,3,0,1]
        a[:,3]=[6,6,5,7,6,6]
        a[:,8]=[0,1,0,0,0,1]
        a[0,4]=1
        class Guard:
            def __len__(self): return 4
            def __getitem__(self,key):
                ids,cols=key
                np.testing.assert_array_equal(ids,[0])
                assert cols==slice(5,7)
                return np.array([[0.,1.]])
        class Cells:
            def __getitem__(self,key):
                assert key==(0,0)
                return Guard()
        j={}
        with patch("karami_response_audit.N",1):
            audit_choices({"MainChoiceData":Cells()},a,j)
        self.assertTrue(j["human_outcome_values_read"])
        self.assertEqual(j["selected_exposed_opportunities"],1)
        self.assertEqual(j["aggregate"]["rows"],1)
