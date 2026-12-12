import unittest
from sensory_source import rtf_text

class TestRTF(unittest.TestCase):
    def test_text_and_groups(self):
        self.assertEqual(rtf_text(br"{\rtf1\ansi{\fonttbl{\f0 font;}}Hello \b world\b0\par \{x\} {\*\generator hidden;}done}"),"Hello world\n{x} done")
    def test_unicode(self):
        self.assertEqual(rtf_text(br"{\rtf1\ansi\uc1 A\u945? B\'e9}"),"Aα Bé")
    def test_binary(self):
        self.assertEqual(rtf_text(br"{\rtf1 A{\pict\bin3 {}}}B}"),"AB")
    def test_invalid(self):
        for s in (b"not rtf",br"{\rtf1",br"{\rtf1\bin99 a}"):
            with self.assertRaises(ValueError):rtf_text(s)

if __name__=="__main__":unittest.main()
