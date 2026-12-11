import unittest,json
import numpy as np
from rtnet_resolution_run import json_scalar
from human_ambiguity_source_audit import gitsha,prov

class SourceAndSerializationTests(unittest.TestCase):
    def test_numpy_scalars(self):
        value={"criterion":np.bool_(False),"number":np.int64(4),"float":np.float64(.5)}
        self.assertEqual(json.loads(json.dumps(value,default=json_scalar,allow_nan=False)),
                         {"criterion":False,"number":4,"float":.5})
        with self.assertRaises(TypeError): json_scalar(object())
    def test_git_blob(self):
        self.assertEqual(gitsha(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(prov(b"")["sha256"],"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
