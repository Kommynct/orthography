import unittest
import numpy as np
import torch
from aligned_prescore import unit,adapter_pairs,distances,sha_array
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
