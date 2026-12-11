import unittest
import numpy as np
from rtnet_geometry_audit import label_matches,orientation

class TestRTNetGeometryAudit(unittest.TestCase):
    def test_exact_index(self):
        a=label_matches(np.array([1,2,3]),np.array([2,4,5]),
                        {"test":np.array([2,4,5,1]),"train":np.array([1,3,4,7])})
        valid=[x for x in a if x["matching_labels"]==3]
        self.assertEqual(len(valid),1)
        self.assertEqual((valid[0]["split"],valid[0]["offset"]),("test",1))

    def test_orientation(self):
        rng=np.random.default_rng(5)
        clean=rng.random((16,28,28))
        x=np.zeros((16,256,256))
        x[:,86:170,86:170]=clean.repeat(3,axis=1).repeat(3,axis=2)
        c=orientation(x.reshape(-1,65536),clean)
        f=orientation(x.transpose(0,2,1).reshape(-1,65536),clean)
        self.assertTrue(c["verified"])
        self.assertTrue(f["verified"])
        self.assertEqual((c["winner"],f["winner"]),("C","F"))
