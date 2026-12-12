import unittest
from targeted_choice_followup import header_probe,source_lines
class Schema(unittest.TestCase):
    def test_header(self):
        self.assertEqual(header_probe(b"participant;response;stimulus")["header"],["participant","response","stimulus"])
        self.assertEqual(header_probe("Reader\tTarget\tChoice\n".encode("utf-16"))["header"],["Reader","Target","Choice"])
    def test_bad_header(self):
        with self.assertRaises(ValueError):header_probe(b"junk")
    def test_code(self):
        r=source_lines(b"x = data.response\n# response\naccuracy = 0.5\nprint(response)\n")
        self.assertEqual(r,[{"line":1,"code":"x = data.response"}])
