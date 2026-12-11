import unittest
import numpy as np
from rtnet_source_audit import describe, HEADER, SPECS

class TestSourceAudit(unittest.TestCase):
    def test_shape_and_duplicate_images(self):
        a = np.zeros((2, 2, 120))
        d = describe(a)
        self.assertEqual(d["possible_image_axes"][0]["unique"], 1)
        self.assertEqual(d["shape"], [2, 2, 120])

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            describe(np.array([np.nan]))

    def test_pins(self):
        self.assertEqual(set(SPECS), {"images", "behavior", "codebook"})
        self.assertEqual(len(HEADER), 12)
        for _, size, sha in SPECS.values():
            self.assertGreater(size, 0)
            self.assertEqual(len(sha), 64)
