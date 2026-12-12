import unittest
from new_learning_sources import audit,SOURCES

class NewSources(unittest.TestCase):
    def test_bounded_metadata(self):
        seen=[]
        def get(url):
            seen.append(url)
            return {"data":[],"links":{}}
        a=audit(get)
        self.assertFalse(a["human_outcomes_read"])
        self.assertFalse(a["protected_outcomes_read"])
        self.assertEqual(set(a["sources"]),set(SOURCES))
        self.assertEqual(len(seen),4)
        self.assertTrue(all(x.startswith("https://api.osf.io/v2/nodes/") for x in seen))
