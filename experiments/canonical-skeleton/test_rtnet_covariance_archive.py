import copy
import unittest
from rtnet_covariance_archive import observation_signature,verify_observations,evaluate_against_archive,failed_replay
from rtnet_covariance_run import LEAD,CONTROLS,REPLAY

def cell():
    return {"n":800,"errors":56,"pairs":[{"target":i,"rival":j,"offers":100,
            "observed_count":1,"predicted_risk":.01} for i in range(1,9) for j in range(1,9) if i!=j],
            "full_nll":1.,"wrong_nll":1.,"brier":.5,"top10_recall":.5,"max_pair_abs_error":.1,
            "observed_error":.07,"predicted_error":.08,"directional_asymmetry_mae":.02,
            "worst_observed_pair":{"abs_error":.1}}

def model():
    return {**cell(),"conditions":{str(k):cell() for k in range(4)}}

class ArchivedComparisonTests(unittest.TestCase):
    def test_observation_counts(self):
        a=model(); b=copy.deepcopy(a)
        verify_observations(a,b)
        b["conditions"]["2"]["pairs"][0]["observed_count"]=2
        b["conditions"]["2"]["pairs"][1]["observed_count"]=0
        with self.assertRaises(ValueError): verify_observations(a,b)
        c=cell(); c["pairs"][0]["rival"]=c["pairs"][1]["rival"]
        with self.assertRaises(ValueError): observation_signature(c)
    def test_unchanged_gates(self):
        old={"models":{k:model() for k in REPLAY}}
        new={k:model() for k in (LEAD,*CONTROLS[6:],"cov_class/factorial")}
        new[LEAD]["full_nll"]=.9; new[LEAD]["wrong_nll"]=.9
        _,g,below,passed=evaluate_against_archive(new,old)
        self.assertTrue(below and passed)
        new[LEAD]["top10_recall"]=.4
        _,g,_,passed=evaluate_against_archive(new,old)
        self.assertFalse(passed)
        self.assertFalse(g["density_14_bias/factorial"]["severe_recall"])
        new[LEAD]["pairs"][0]["observed_count"]=2
        with self.assertRaises(ValueError): evaluate_against_archive(new,old)
    def test_failed_replay_retained(self):
        v=failed_replay()
        self.assertEqual(len(v),2)
        self.assertTrue(all(not c["passed"] and c["tolerance"]==1e-7 for c in v.values()))
