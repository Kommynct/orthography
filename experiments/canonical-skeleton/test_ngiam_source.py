import unittest
from ngiam_source import windows
class TestSource(unittest.TestCase):
    def test_windows(self):
        x=windows("a\nb\nallShapes=randperm(nShapes)\nd\ne\nf\n")
        self.assertEqual([v["line"] for v in x],[1,2,3,4,5])
    def test_no_response_fixture(self):
        self.assertEqual(windows("unrelated text"),[])
