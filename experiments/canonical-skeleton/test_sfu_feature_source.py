import unittest
from sfu_feature_source import Metadata, header_only

class SourceTest(unittest.TestCase):
    def test_header(self):
        self.assertEqual(header_only(b'Subject,Response,CorrectResponse,"Feature1Value"\r\n'),
                         ["Subject", "Response", "CorrectResponse", "Feature1Value"])
        with self.assertRaises(ValueError):
            header_only(b"Subject,Response")
        with self.assertRaises(ValueError):
            header_only(b"Response,Response\n")

    def test_links(self):
        p = Metadata("https://summit.sfu.ca/item/42")
        p.feed('<title>Source</title><a href="/file/123">Data</a><a href="https://other.org/x.csv">Other</a>')
        self.assertEqual(p.links, {"https://summit.sfu.ca/file/123"})
        self.assertEqual(p.title, ["Source"])
