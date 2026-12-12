import unittest
from fumpered_mapping import image_key
class Mapping(unittest.TestCase):
    def test_stimulus(self):
        self.assertEqual(image_key("Shape 3 (2).tif"),{"name":"Shape 3 (2).tif","numeric_tokens":[3,2]})
    def test_reject(self):
        self.assertIsNone(image_key("participant_3.png"))
        self.assertIsNone(image_key("data.mat"))
        self.assertIsNone(image_key("../shape.png"))
