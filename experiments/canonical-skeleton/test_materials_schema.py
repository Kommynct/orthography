import unittest
from materials_schema import readme_lines,font_metadata
class Schema(unittest.TestCase):
    def test_readme(self):
        self.assertEqual(readme_lines(b"Column 1: target\nMean accuracy: 0.5\nresponse 1,2,3,4,5,6,7,8,9\n"),[{"line":1,"text":"Column 1: target"}])
    def test_fonts(self):
        x=font_metadata(b"{\\rtf1{\\fonttbl{\\f0\\fnil BACS;}{\\f1\\fswiss Arial;}}\\f0 PRIVATE BODY}")
        self.assertEqual(x["fonts"],[{"number":0,"name":"BACS"},{"number":1,"name":"Arial"}])
        self.assertNotIn("PRIVATE",repr(x))
