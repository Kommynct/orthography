import unittest
import numpy as np
import torch
from aligned_prescore import unit,adapter_pairs,distances,sha_array,optical
class Prescore(unittest.TestCase):
    def test_normalization(self):
        a=unit(np.array([[1.,2.],[3.,4.]]))
        np.testing.assert_allclose(np.linalg.norm(a,axis=1),1,atol=1e-6)
        self.assertEqual(sha_array(a),sha_array(a.copy()))
    def test_adapter_validation(self):
        a={}
        for i in range(12):
            for k,shape in (("A",(16,768)),("B",(2304,16))):
                a[f"base_model.model.extractor_list.0.model.blocks.{i}.attn.qkv.lora_{k}.weight"]=torch.zeros(shape)
        self.assertEqual(len(adapter_pairs(a)),12)
        a.pop(next(iter(a)))
        with self.assertRaises(ValueError):adapter_pairs(a)

    def test_zero_contrast_optical(self):
        a=np.full((3,224,224,3),255,np.uint8)
        a[1,70:140,90:130]=0
        a[2]=0
        x,zero=optical(a)
        self.assertEqual([r["index"] for r in zero],[0,2])
        np.testing.assert_array_equal(x[[0,2]],0)
        self.assertAlmostEqual(float(np.linalg.norm(x[1])),1,places=6)
        self.assertEqual(zero[0]["rgb_min"],[255]*3)
        with self.assertRaises(ValueError):unit(np.zeros(5))
