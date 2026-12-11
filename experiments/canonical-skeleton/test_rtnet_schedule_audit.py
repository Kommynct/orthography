import unittest
import tempfile
from pathlib import Path
import numpy as np
from rtnet_schedule_audit import condition, image_array, design_rows, HEADER

class TestScheduleAudit(unittest.TestCase):
    def test_condition(self):
        self.assertEqual(condition("Difficult","Speed focus"),"difficult_speed_focus")
        with self.assertRaises(ValueError): condition("1","1")

    def test_axis(self):
        x,y,axis=image_array(np.ones((4,4,3)),np.array([1,2,3]),4,4)
        self.assertEqual(x.shape,(3,4,4))
        self.assertEqual(axis,2)
        with self.assertRaises(ValueError):
            image_array(np.ones((3,3,3)),np.array([1,2,3]),3,3)

    def test_flat_storage_not_reconstructed(self):
        a=np.arange(48).reshape(3,16)
        x,y,axis=image_array(a,np.array([1,2,3]),4,4)
        self.assertEqual(x.shape,(3,16))
        np.testing.assert_array_equal(x,a)
        self.assertEqual(axis,0)

    def test_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.csv"
            p.write_text(",".join(HEADER)+"\neasy,speed,1,1,2,UNINTERPRETED,UNINTERPRETED,UNINTERPRETED,UNINTERPRETED,UNINTERPRETED,0,99\n")
            self.assertEqual(list(design_rows(p)),[("easy","speed","1","1","2","0","99")])
