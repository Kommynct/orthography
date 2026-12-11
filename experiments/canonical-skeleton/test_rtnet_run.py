import unittest
import numpy as np
from rtnet_run import published_sample

class TestPublishedSample(unittest.TestCase):
    def test_effective_exclusions(self):
        # Synthetic regression fixture, never treated as human evidence.
        subjects=np.repeat(np.arange(1,7),10)
        speed=np.tile([0,1],30)
        rt=np.tile([2.,1.],30); rt[10:20]=1.
        confidence=np.repeat([3,3,4,3,1,3],10)
        correct=np.tile([1]*8+[0]*2,6)
        correct[30:40]=0
        keep,info=published_sample(subjects,speed,rt,confidence,correct)
        self.assertEqual(set(subjects[keep]),{1,6})
        self.assertEqual(info["speed_instruction_exclusions"],1)
        self.assertEqual(info["accuracy_exclusions"],1)
        self.assertEqual(info["confidence_floor_exclusions"],1)
        self.assertEqual(info["confidence_ceiling_exclusions"],1)
    def test_reported_zero_accuracy_policy(self):
        subjects=np.repeat(np.arange(1,4),10)
        speed=np.tile([0,1],15)
        rt=np.tile([2.,1.],15)
        confidence=np.repeat([3,3,4],10)
        correct=np.tile([1]*8+[0]*2,3)
        correct[10:20]=0
        primary,a=published_sample(subjects,speed,rt,confidence,correct,apply_accuracy=False)
        strict,b=published_sample(subjects,speed,rt,confidence,correct,apply_accuracy=True)
        self.assertEqual(set(subjects[primary]),{1,2})
        self.assertEqual(set(subjects[strict]),{1})
        self.assertEqual(a["literal_accuracy_violations_after_speed"],1)
        self.assertEqual(a["accuracy_exclusions"],0)
        self.assertEqual(b["accuracy_exclusions"],1)

    def test_threshold_boundaries(self):
        subjects=np.ones(20)
        speed=np.tile([0,1],10)
        rt=np.tile([2,1],10)
        confidence=np.array([3]*3+[4]*17)
        correct=np.array([1]*19+[0])
        keep,info=published_sample(subjects,speed,rt,confidence,correct)
        self.assertTrue(keep.all())
        self.assertEqual(info["confidence_ceiling_exclusions"],0)
