import unittest
import numpy as np
from rtnet_run import published_sample

class TestPublishedSample(unittest.TestCase):
    def test_effective_exclusions(self):
        # Synthetic unit fixture, not human observations.
        subjects=np.repeat(np.arange(1,5),2)
        speed=np.tile([0,1],4)
        rt=np.array([2,1,1,1,2,1,2,1],dtype=float)
        confidence=np.array([3,3,1,1,4,4,3,4])
        keep,info=published_sample(subjects,speed,rt,confidence)
        np.testing.assert_array_equal(keep,[True,True,False,False,False,False,True,True])
        self.assertEqual(info["speed_instruction_exclusions"],1)
        self.assertEqual(info["confidence_exclusions"],1)
    def test_confidence_boundary(self):
        subjects=np.ones(20)
        speed=np.tile([0,1],10)
        rt=np.tile([2,1],10)
        confidence=np.array([3]*3+[4]*17)
        keep,info=published_sample(subjects,speed,rt,confidence)
        self.assertTrue(keep.all())
        self.assertEqual(info["confidence_exclusions"],0)
