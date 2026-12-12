import unittest
from patchwork_exp5 import BOOKS,stimulus_inventory

class Exp5(unittest.TestCase):
    def fixtures(self):
        return [{"type":"blob","mode":"100644","path":f"{c}/{phase}/Category {cat}/{i}.png","sha":"a"*40}
                 for c in BOOKS for phase,n in (("Train",100),("Test",15)) for cat in range(1,6) for i in range(n)]
    def test_inventory(self):
        a=self.fixtures()
        r=stimulus_inventory(a)
        self.assertEqual(sum(x["count"] for x in r.values()),2300)
        self.assertEqual(r,stimulus_inventory(a[::-1]))
        self.assertEqual(r["Patch"]["groups"]["Test"]["1"],15)
    def test_duplicate_rejected(self):
        a=self.fixtures()
        a[-1]=a[0]
        with self.assertRaises(ValueError):stimulus_inventory(a)
    def test_invalid_path_rejected(self):
        a=self.fixtures()
        a[-1]["path"]="Size/Test/Category 5/999.png"
        with self.assertRaises(ValueError):stimulus_inventory(a)
