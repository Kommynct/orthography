import unittest,tempfile
from pathlib import Path
import numpy as np
from scipy.io import savemat
from ngiam_mat import project_structs
class TestMat(unittest.TestCase):
    def test_projection(self):
        for compressed in (False,True):
            with tempfile.TemporaryDirectory() as t:
                p=Path(t)/"test.mat"
                a=np.arange(18).reshape(3,6)
                savemat(p,{"data":{"allShapes":a,"allShapeResponses":np.array([["ignored"]]),"thisCondition":2},"participant":{"ID":999}},do_compression=compressed)
                d,s=project_structs(p,{"data":{"allShapes","thisCondition"}})
                self.assertEqual(set(d["data"]),{"allShapes","thisCondition"})
                self.assertTrue(np.array_equal(d["data"]["allShapes"],a))
                self.assertIn("allShapeResponses",s["data"])
                self.assertNotIn("participant",d)
    def test_missing(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"test.mat";savemat(p,{"data":{"x":1}})
            with self.assertRaises(ValueError):project_structs(p,{"data":{"not_here"}})
