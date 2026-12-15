import unittest
import numpy as np

import structural_identity_attribution as a

class Tests(unittest.TestCase):
    def test_ablation_masks(self):
        scores=np.zeros((3,6,9,9),float)
        scores[0,0,0,0]=.75
        scores[1,1,1,1]=.75
        scores[2,2,0,1]=.75
        channels=[f"{n}/{k}" for n in a.SIZES for k in ("raw","minimized")]
        masks,counts=a.pair_masks(scores,channels)
        self.assertEqual(masks["all_nominal"].tolist(),[False,True,True])
        self.assertEqual(masks["all_matched_phase"].tolist(),[False,False,True])
        self.assertEqual(masks["all_independent"].tolist(),[False,False,False])
        self.assertEqual(masks["omit_14/raw"].tolist(),[True,False,False])
        self.assertEqual(counts["added_by_matched_phases"],1)
        self.assertEqual(counts["added_by_independent_phases"],1)
        scores.fill(.74)
        masks,_=a.pair_masks(scores,channels)
        self.assertTrue(masks["all_independent"].all())

    def test_capacity_with_domain(self):
        keys=[(0,1,0,0),(0,2,0,0),(1,2,0,0)]
        result=a.capacity([True,False,True],keys,["a","b","c"],5)
        self.assertEqual(result["size"],1)
        self.assertEqual(result["tested_pairs"],1)
        self.assertEqual(result["compatible_pairs"],0)

if __name__=="__main__":unittest.main()
